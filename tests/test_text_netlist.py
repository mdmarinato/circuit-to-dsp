"""Text and Markdown netlists keep provenance and bounded parsing work."""

from contextlib import closing
from http.client import HTTPConnection
from http.server import HTTPServer
import json
from pathlib import Path
import subprocess
import sys
import threading
import unittest

from app import ConverterHandler
from circuit2dsp.circuit_graph import parse_netlist, parse_text_netlist, to_netlist
from circuit2dsp.converter import analyze_netlist

ROOT = Path(__file__).resolve().parents[1]
DECK = "R1 in out 1k\nC1 out 0 10n"


class TextNetlistTests(unittest.TestCase):
    def test_resistor_decimal_marker_at_either_end(self):
        for token, fixed in [("47R", "47"), ("R47", "0.47"), ("r047", "0.047")]:
            graph = parse_netlist(DECK.replace("1k", token))
            self.assertEqual(to_netlist(graph), to_netlist(parse_netlist(DECK.replace("1k", fixed))))
        for token in ("R", "0R", "R0", "R4R7", "47RR"):
            with self.assertRaises(ValueError):
                parse_netlist(DECK.replace("1k", token))
        for token in ("47R", "R47", "4R7"):
            with self.assertRaises(ValueError):
                parse_netlist(DECK.replace("10n", token))

    def test_valid_markdown_fences_keep_line_numbers(self):
        for label in ("spice", "NETLIST", "cir", "net"):
            for fence in ("```", "~~~~"):
                with self.subTest(label=label, fence=fence):
                    text = f"# Circuit\n\n   {fence} {label} {{#filter}}\n{DECK}\n {fence + fence[0]} \n"
                    graph = parse_text_netlist(text.replace("\n", "\r\n"), markdown=True)
                    self.assertEqual(to_netlist(graph), to_netlist(parse_netlist(DECK)))
                    self.assertEqual([part["origin"]["line"] for part in graph["components"]], [4, 5])

    def test_non_circuit_fence_then_netlist_and_nested_directives(self):
        text = "# Example\n```python\nprint('not a circuit')\n```\n" \
               "````spice\n.netlist\n" + DECK + "\n.end\n````\n"
        graph = parse_text_netlist(text, markdown=True)
        self.assertEqual([part["origin"]["line"] for part in graph["components"]], [7, 8])
        self.assertEqual(analyze_netlist(text.encode(), markdown=True)["source"],
                         analyze_netlist(DECK.encode())["source"])

    def test_raw_directives_case_whitespace_and_offset(self):
        text = "heading\n\t.NETLIST  \n* comment\n" + DECK + "\n .END\nfooter"
        graph = parse_text_netlist(text, markdown=True)
        self.assertEqual([part["origin"]["line"] for part in graph["components"]], [4, 5])
        graph = parse_netlist(text, page=2, first_line=10)
        self.assertEqual([part["origin"] for part in graph["components"]],
                         [{"kind": "pdf_text", "line": 13, "page": 2},
                          {"kind": "pdf_text", "line": 14, "page": 2}])

    def test_bounded_scientific_literals_match_decimal_graph_and_dsp(self):
        scientific = "R1 in out 1E+3\nC1 out 0 1e-8"
        fixed = "R1 in out 1000\nC1 out 0 0.00000001"
        for deck, markdown, line in (
            (scientific, False, 1),
            (f"# Circuit\n```spice\n{scientific}\n```", True, 3),
            (f".netlist\n{scientific}\n.end", False, 2),
        ):
            with self.subTest(markdown=markdown, line=line):
                built = analyze_netlist(deck.encode(), markdown=markdown)
                reference = analyze_netlist(fixed.encode())
                self.assertEqual(built["source"], reference["source"])
                self.assertEqual(to_netlist(built["graph"]), to_netlist(reference["graph"]))
                self.assertEqual(built["graph"]["components"][0]["origin"]["line"], line)
        for value in ("1e-18", "1e12", ".5e+1", "1E+003"):
            with self.subTest(value=value):
                self.assertEqual(parse_netlist(f"R1 in out {value}")["components"][0]["value"], float(value))

    def test_scientific_literals_do_not_accept_expressions_or_outsize_values(self):
        for value in ("1e-19", "1e13", "1e999", "1e0001", "0e4", "-1e-8",
                      "1e3meg", "{1e3}", "1e3*2", ("1" * 29) + "e-24"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "finite and positive"):
                parse_netlist(f"R1 in out {value}")

    def test_multiple_and_malformed_blocks_are_refused(self):
        valid = "```spice\n" + DECK + "\n```"
        raw = ".netlist\n" + DECK + "\n.end"
        for text in (valid + "\n" + valid, raw + "\n" + raw,
                     valid + "\n" + raw, raw + "\n" + valid,
                     "````spice\n" + DECK + "\n```",
                     "```spice\n" + DECK + "\n~~~",
                     "```spice\n" + DECK, ".netlist\n" + DECK):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_text_netlist(text, markdown=True)

    def test_model_card_unsupported_even_outside_selected_block(self):
        text = ".MODEL Dcustom D\n.netlist\nD1 in out DSI\n.end"
        with self.assertRaisesRegex(ValueError, "Custom diode"):
            parse_netlist(text)

    def test_subcircuit_declarations_cannot_be_flattened_into_top_level_parts(self):
        for text, markdown, line in (
            (".subckt filter in out\n" + DECK + "\n.ends filter\n.end", False, 1),
            ("heading\n.netlist\n" + DECK + "\n\t.EnDs f\n.end", True, 5),
            ("# Example\n\n```spice\n  .SuBcKt f in out\n" + DECK + "\n```", True, 4),
        ):
            with self.subTest(markdown=markdown, line=line):
                with self.assertRaisesRegex(ValueError, rf"hierarchy.*line {line}\b"):
                    parse_text_netlist(text, markdown=markdown)
        comment_only = "* .subckt is not a directive\n" + DECK
        self.assertEqual(to_netlist(parse_netlist(comment_only)), to_netlist(parse_netlist(DECK)))

    def test_explicit_model_file_is_not_replaced_by_a_builtin_diode(self):
        bare = b"R1 in out 1k\nD1 out 0 DSI"
        baseline = analyze_netlist(bare)["source"]
        self.assertIn("Static Shockley", baseline)
        for directive in (".include", ".Inc", ".LIB"):
            for markdown in (False, True):
                with self.subTest(directive=directive, markdown=markdown):
                    data = bare + b'\n  ' + directive.encode() + b' "not-loaded.lib"'
                    line = 3
                    if markdown:
                        data = b"```spice\n" + data + b"\n```"
                        line += 1
                    with self.assertRaisesRegex(ValueError, rf"model file.*line {line}\b") as refused:
                        analyze_netlist(data, markdown=markdown)
                    self.assertNotIn("not-loaded.lib", str(refused.exception))
        self.assertEqual(analyze_netlist(bare + b"\n* .include is a comment")["source"], baseline)

    def test_flat_deck_cannot_flatten_conditional_topology(self):
        base = DECK.encode()
        inactive = b"\n.If (0)\nR2 out 0 1k\n.endif"
        for data, markdown, directive, line in (
            (base + inactive, False, ".if", 3),
            (base + inactive.replace(b".If (0)", b".If(0)"), False, ".if", 3),
            (b"# Circuit\n```spice\n" + base + inactive + b"\n```", True, ".if", 5),
            (b".if (0)\n.netlist\n" + base + b"\n.end\n.endif", True, ".if", 1),
            (base + b"\n\t.ELSEIF (1)\nR2 out 0 1k", False, ".elseif", 3),
            (base + b"\n.else\nR2 out 0 1k", False, ".else", 3),
            (base + b"\n.endif", False, ".endif", 3),
        ):
            with self.subTest(data=data), self.assertRaisesRegex(
                ValueError, rf"conditional topology .*{directive[1:]}.* on line {line}\b"
            ):
                analyze_netlist(data, markdown=markdown)
        comment = base + b"\n* .if (0) is just a comment"
        self.assertEqual(analyze_netlist(comment)["source"], analyze_netlist(base)["source"])

        bare = b"R1 in out 10k\nD1 out 0 DSI"
        baseline = analyze_netlist(bare)["source"]
        self.assertIn("27 C", baseline)
        self.assertEqual(analyze_netlist(bare + b"\n* .temp 80")["source"], baseline)
        for data, markdown, line in (
            (bare + b"\r\n\t.TeMp 80\r\n.end", False, 3),
            (b".netlist\n" + bare + b"\n.temp 27\n.end", False, 4),
            (b"# Circuit\n```spice\n" + bare + b"\n.temp 27 80\n```", True, 5),
            (DECK.encode() + b"\n.temp 80", False, 3),
        ):
            with self.subTest(data=data), self.assertRaisesRegex(
                ValueError, rf"temperature .* on line {line}\b"
            ):
                analyze_netlist(data, markdown=markdown)

    def test_flat_deck_cannot_drop_temperature_options_or_continuations(self):
        bare = b"R1 in out 10k\nD1 out 0 DSI"
        baseline = analyze_netlist(bare)["source"]
        for row, option, line in (
            (b".options TEMP=80", "temp", 3),
            (b".OpTiOn tnom = 80", "tnom", 3),
            (b".opt reltol=1e-9,tnom=80", "tnom", 3),
            (b".optio tnom=80", "tnom", 3),
            (b".options reltol=1e-9\n* explanatory comment\n+ tnom=80", "tnom", 5),
        ):
            for markdown, prefix, suffix in ((False, b"", b""), (True, b"```spice\n", b"\n```")):
                data = prefix + bare + b"\n" + row + suffix
                with self.subTest(row=row, markdown=markdown), self.assertRaisesRegex(
                    ValueError, rf"temperature option \({option}\) on line {line + int(markdown)}\b"
                ):
                    analyze_netlist(data, markdown=markdown)
        for row in (b".options reltol=1e-9 ; tnom=80", b".options reltol=1e-9 $ temp=80",
                    b".options reltol=1e-9 // tnom=80", b"* .option tnom=80",
                    b".options nottemp=80"):
            with self.subTest(row=row):
                self.assertEqual(analyze_netlist(bare + b"\n" + row)["source"], baseline)

    def test_flat_deck_rejects_active_records_after_end(self):
        controls = ("R2 out 0 1k", ".temp 27", ".end", "+ continuation")
        for line in controls:
            with self.subTest(line=line), self.assertRaisesRegex(
                ValueError, r"after \.end on line 3.*line 5"
            ):
                parse_text_netlist(DECK + "\r\n \t.EnD \r\n* comment\r\n" + line)
        with self.assertRaisesRegex(ValueError, r"after \.end on line 5.*line 6"):
            parse_text_netlist("# Test\n```spice\n" + DECK + "\n.end\nR2 out 0 1k\n```",
                               markdown=True)

    def test_flat_deck_allows_comments_after_end_and_keeps_provenance(self):
        text = DECK + "\n.end\n* R2 out 0 1k is only a note\n\t"
        graph = parse_text_netlist(text)
        self.assertEqual(to_netlist(graph), to_netlist(parse_netlist(DECK)))
        self.assertEqual([part["origin"]["line"] for part in graph["components"]], [1, 2])

    def test_local_http_unsupported_dependencies_refused_before_flat_export(self):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def post(path, content):
            with closing(HTTPConnection("127.0.0.1", server.server_port, timeout=5)) as connection:
                connection.request("POST", path, content.encode(), {"Content-Type": "text/plain"})
                reply = connection.getresponse()
                return reply.status, reply.read()

        try:
            subckt = ".subckt filter in out\n" + DECK + "\n.ends filter\n.end"
            for mount in ("", "/circuit2vult"):
                include = DECK + '\n.include "not-loaded.lib"'
                thermal = "R1 in out 10k\nD1 out 0 DSI\n.temp 80\n.end"
                option = "R1 in out 10k\nD1 out 0 DSI\n.OPT TNOM=80\n.end"
                conditional = DECK + "\n.if (0)\nR2 out 0 1k\n.endif\n.end"
                post_end = DECK + "\n.end\nR2 out 0 1k"
                for route in ("/circuit-graph", "/analyze", "/convert", "/netlist", "/wdf"):
                    for deck, diagnostic in ((subckt, b"hierarchy"), (include, b"model file"),
                                             (post_end, b"after .end"), (thermal, b"temperature"),
                                             (conditional, b"conditional topology"),
                                             (option, b"temperature option")):
                        with self.subTest(mount=mount, route=route, diagnostic=diagnostic):
                            status, reply = post(mount + route, deck)
                            self.assertEqual(status, 422, reply)
                            self.assertIn(diagnostic, reply)
                            if diagnostic == b"temperature":
                                self.assertIn(b"(.temp) on line 3", reply)
                            self.assertNotIn(b"not-loaded.lib", reply)
                status, reply = post(mount + "/circuit-graph", DECK)
                self.assertEqual(status, 200, reply)
                self.assertEqual(json.loads(reply)["netlist"], to_netlist(parse_netlist(DECK)))
        finally:
            server.shutdown()
            thread.join(5)
            server.server_close()

    def test_unterminated_input_finishes_without_repeated_suffix_search(self):
        # A separate local subprocess bounds the regression time on the old
        # implementation; these are synthetic malformed documents only.
        script = (
            "from circuit2dsp.circuit_graph import parse_text_netlist\n"
            "import sys\n"
            "try:\n"
            " parse_text_netlist(sys.stdin.read(), markdown=True)\n"
            "except ValueError:\n"
            " sys.exit(0)\n"
            "sys.exit(1)\n"
        )
        for line in ("```spice\n", ".netlist\n"):
            with self.subTest(line=line):
                result = subprocess.run([sys.executable, "-c", script], cwd=ROOT,
                                        text=True, input=line * 12000,
                                        capture_output=True, timeout=5, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_explicit_spice_shunt_options_are_not_silently_removed(self):
        bare = b"R1 in out 10k\nD1 out 0 DSI"
        reference = analyze_netlist(bare)["source"]
        for deck, markdown, name, line in (
            (bare + b"\n.options rshunt=1k", False, "rshunt", 3),
            (bare + b"\n.OpTiO reltol=1e-6,gMIN = 1m", False, "gmin", 3),
            (b".netlist\n" + bare + b"\n.opt reltol=1e-6\n* comment\n+ rshunt=1k\n.end",
             False, "rshunt", 6),
            (b"# Circuit\n```spice\n" + bare + b"\n.option gmin=1e-3\n```",
             True, "gmin", 5),
            (DECK.encode() + b"\n.options rshunt=1k", False, "rshunt", 3),
        ):
            with self.subTest(deck=deck), self.assertRaisesRegex(
                ValueError, rf"SPICE conductance option \({name}\) on line {line}\b"
            ):
                analyze_netlist(deck, markdown=markdown)
        for row in (b"* .option rshunt=1k", b".option reltol=1e-7 ; rshunt=1k",
                    b".opt reltol=1e-7 // gmin=1m", b".opt gminsteps=0", b".opt abstol=1e-9"):
            with self.subTest(row=row):
                self.assertEqual(analyze_netlist(bare + b"\n" + row)["source"], reference)

    def test_local_http_scientific_component_values_export_same_netlist(self):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for mount in ("", "/circuit2vult"):
                for deck, mime, status in (
                    ("R1 in out 1e3\nC1 out 0 1e-8", "text/plain", 200),
                    ("```spice\nR1 in out 1e3\nC1 out 0 1e-8\n```", "text/markdown", 200),
                    ("R1 in out 1e13\nC1 out 0 1e-8", "text/plain", 422),
                ):
                    with self.subTest(mount=mount, mime=mime, status=status):
                        with closing(HTTPConnection("127.0.0.1", server.server_port, timeout=5)) as connection:
                            connection.request("POST", mount + "/netlist", deck.encode(), {"Content-Type": mime})
                            reply = connection.getresponse()
                            body = reply.read()
                            self.assertEqual(reply.status, status, body)
                            if status == 200:
                                self.assertEqual(body, b".netlist\nr1 in out 1000\nc1 out 0 0.00000001\n.end")
        finally:
            server.shutdown()
            thread.join(5)
            server.server_close()

    def test_local_http_markdown_rejects_then_accepts_next_request(self):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for data, status in ((b"```spice\n" * 3000, 422),
                                 (("```netlist\n" + DECK + "\n```").encode(), 200)):
                with self.subTest(status=status):
                    connection = HTTPConnection("127.0.0.1", server.server_port, timeout=5)
                    try:
                        connection.request("POST", "/circuit-graph", data,
                                           {"Content-Type": "text/markdown"})
                        response = connection.getresponse()
                        body = response.read()
                        self.assertEqual(response.status, status)
                        if status == 200:
                            value = json.loads(body)
                            self.assertEqual(value["netlist"], to_netlist(parse_netlist(DECK)))
                            self.assertEqual([part["origin"]["line"] for part in value["graph"]["components"]], [2, 3])
                    finally:
                        connection.close()
        finally:
            server.shutdown()
            thread.join()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
