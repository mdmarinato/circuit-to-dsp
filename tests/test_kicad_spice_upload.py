"""Treat KiCad-style SPICE as a bounded circuit description, not as code."""

from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
from pathlib import Path
import json
from threading import Thread
import unittest
from unittest.mock import patch

from app import ConverterHandler
from circuit2dsp.circuit_graph import parse_text_netlist, to_netlist
from circuit2dsp.converter import analyze_netlist
from circuit2dsp.kicad_spice import read_kicad_style_spice
from circuit2vult.automatic import read_components
from circuit2vult.schmitt_factory import compile_profile
from circuit2vult.timer_pair import compile_timer_pair


RC = b".title KiCad schematic\nC1 /OUT GND 100n\nR1 /IN /OUT 10k\n.end\n"
RLC = (b".title KiCad schematic\nC1 /OUT GND 100n\n"
       b"R1 /IN Net-_L1-Pad1_ 300\nL1 Net-_L1-Pad1_ /OUT 100m\n.end\n")


class KiCadStyleSpice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server=HTTPServer(("127.0.0.1",0),ConverterHandler)
        cls.address=server.server_address
        cls.addClassCleanup(server.server_close)
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        cls.addClassCleanup(thread.join)
        cls.addClassCleanup(server.shutdown)

    def upload(self,path,data,expected=200,content="text/plain"):
        conn=HTTPConnection(*self.address,timeout=12)
        try:
            conn.request("POST",path,data,{"Content-Type":content})
            response=conn.getresponse()
            payload=response.read()
            self.assertEqual(response.status,expected,payload)
            return payload
        finally:
            conn.close()

    def test_passive_ac_deck_has_audited_unit_source_but_does_not_execute_sweep(self):
        original = (b"Test transfer of an RC circuit\nVtest in 0 DC 0 AC 1\n"
                    b"R1 in out 10k\nC1 out 0 100n\n.ac dec 20 10 100k\n.end\n")
        control = to_netlist(read_kicad_style_spice(RC))
        for mount in ("", "/circuit2vult"):
            with self.subTest(mount=mount), patch("app.subprocess.run", side_effect=AssertionError("no execution")):
                view = json.loads(self.upload(mount + "/circuit-graph", original))
                audit = view["graph"]["native_spice"]
                self.assertEqual(audit["format"], "passive_spice_ac_test")
                self.assertEqual(audit["source_sha256"], sha256(original).hexdigest())
                self.assertEqual(audit["test_source"]["line"], 2)
                self.assertEqual(audit["ac_sweep"], {"line": 5, "points_per_decade": 20,
                                                    "start_hz": 10.0, "stop_hz": 100000.0})
                self.assertEqual([p["origin"]["line"] for p in view["graph"]["components"]], [3, 4])
                self.assertEqual(set(view["netlist"].splitlines()), set(control.splitlines()))
                self.assertIn(b"filter_sample", self.upload(mount + "/convert", view["netlist"].encode()))
                self.upload(mount + "/convert", original, 422)
                for raw in (
                    original.replace(b"DC 0", b"DC 1"),
                    original.replace(b"AC 1", b"AC 2"),
                    original.replace(b"Vtest in 0", b"Vtest 0 in"),
                    original.replace(b".ac dec", b".tran"),
                    original.replace(b".ac dec 20 10 100k", b".ac dec 20 100k 10"),
                    original.replace(b".end", b".include library.lib\n.end"),
                    original.replace(b".ac ", b"Vextra in 0 DC 0 AC 1\n.ac "),
                    original.replace(b".end", b".end\nR3 in out 1k")
                ):
                    self.upload(mount + "/circuit-graph", raw, 422)

    def test_passive_ac_source_position_does_not_change_the_export(self):
        prefix = b"Owned reordered RC sweep\n"
        parts = [b"R1 in out 1k", b"C1 out 0 100n"]
        source = b"Vtest in 0 DC 0 AC 1"
        sweep = b".ac lin 3 1k 3k"
        for mount in ("", "/circuit2vult"):
            baseline = None
            for index in range(3):
                rows = parts[:index] + [source] + parts[index:]
                raw = prefix + b"\n".join(rows + [sweep, b".end"])
                with self.subTest(mount=mount, index=index), patch(
                    "app.subprocess.run", side_effect=AssertionError("Unexpected deck execution")
                ):
                    view = json.loads(self.upload(mount + "/circuit-graph", raw))
                    audit = view["graph"]["native_spice"]
                    self.assertEqual(audit["source_sha256"], sha256(raw).hexdigest())
                    self.assertEqual(audit["test_source"]["line"], index + 2)
                    self.assertEqual(audit["ac_sweep"]["line"], 5)
                    self.assertEqual([p["origin"]["line"] for p in view["graph"]["components"]],
                                     [i + 2 for i in range(3) if i != index])
                    self.assertEqual(view["netlist"], ".netlist\nr1 in out 1k\nc1 out 0 100n\n.end")
                    rendered = self.upload(mount + "/convert", view["netlist"].encode())
                    self.assertIn(b"filter_sample", rendered)
                    if baseline is not None:
                        self.assertEqual(rendered, baseline)
                    baseline = rendered
                    self.upload(mount + "/convert", raw, 422)
                    for altered in (
                        raw.replace(b"DC 0", b"DC 1"),
                        raw.replace(b"AC 1", b"AC 2"),
                        raw.replace(b"Vtest in 0", b"Vtest out 0"),
                        raw.replace(sweep, b"Vextra in 0 AC 1\n" + sweep),
                        raw.replace(sweep, b".include unknown.lib\n" + sweep),
                    ):
                        self.upload(mount + "/circuit-graph", altered, 422)

    def test_linear_and_octave_ac_sweeps_are_audited_but_never_run(self):
        prefix = b"Owned RC sweep\nV1 in 0 AC 1\nR1 in out 1k\nC1 out 0 100n\n"
        for mount in ("", "/circuit2vult"):
            with patch("app.subprocess.run", side_effect=AssertionError("no deck execution")):
                for sweep, key, points, stop in (
                    (b".Ac LiN 3 1e3 3E+3", "points", 3, 3000.0),
                    (b".ac oct 2 1e3 4k", "points_per_octave", 2, 4000.0),
                ):
                    with self.subTest(mount=mount, sweep=sweep):
                        raw = prefix + sweep + b"\n.end"
                        view = json.loads(self.upload(mount + "/circuit-graph", raw))
                        audit = view["graph"]["native_spice"]
                        self.assertEqual(audit["source_sha256"], sha256(raw).hexdigest())
                        self.assertEqual(audit["ac_sweep"], {
                            "line": 5, key: points, "start_hz": 1000.0, "stop_hz": stop,
                        })
                        self.assertEqual(view["netlist"], ".netlist\nr1 in out 1k\nc1 out 0 100n\n.end")
                        self.assertIn(b"filter_sample", self.upload(mount + "/convert", view["netlist"].encode()))
                        self.upload(mount + "/convert", raw, 422)
                for sweep in (b".ac lin 3 1k5 3k5", b".ac lin 0 1k 3k",
                              b".ac oct 1000 1k 3k", b".ac lin 3 1e-7 3k",
                              b".ac lin 3 1k 1e10", b".ac lin 3 3k 1k",
                              b".ac unknown 3 1k 3k", b".ac lin 3 1k 3k\n.print ac v(out)"):
                    with self.subTest(mount=mount, rejected=sweep):
                        self.upload(mount + "/circuit-graph", prefix + sweep + b"\n.end", 422)

    def test_passive_ac_zero_bias_shorthands_and_inert_gaps(self):
        for source in ("0 AC 1", "AC 1", "DC 0 AC 1"):
            original = ("Tutorial passives\n\n* Source follows\n"
                        f"V1 in 0 {source}\nR1 in out 10k\nC1 out 0 100n\n"
                        "\n.ac dec 5 10m 1k\n\n* Probe annotation only\n\n.end\n").encode()
            for mount in ("", "/circuit2vult"):
                with self.subTest(mount=mount, source=source), patch(
                    "app.subprocess.run", side_effect=AssertionError("no deck execution")
                ):
                    view = json.loads(self.upload(mount + "/circuit-graph", original))
                    audit = view["graph"]["native_spice"]
                    self.assertEqual(audit["source_sha256"], sha256(original).hexdigest())
                    self.assertEqual(audit["test_source"]["line"], 4)
                    self.assertEqual(audit["ac_sweep"]["line"], 8)
                    self.assertEqual([part["origin"]["line"] for part in view["graph"]["components"]], [5, 6])
                    self.assertIn(b"filter_sample", self.upload(mount + "/convert", view["netlist"].encode()))
                    self.upload(mount + "/convert", original, 422)
                    for before, after in (
                        (b".end", b".op\n.end"),
                        (b".end", b"R2 in out 100\n.end"),
                        (b"* Source follows", b".include other.cir"),
                        (b"AC 1", b"AC 1 45"),
                        (b"AC 1", b"AC 1 SIN(0 1 1k)"),
                        (b"AC 1", b"AC 2"),
                    ):
                        self.upload(mount + "/circuit-graph", original.replace(before, after), 422)

    def test_powered_oscillators_still_reach_typed_compilers(self):
        fixtures = Path(__file__).resolve().parents[1] / "fixtures" / "factory"
        cases = (
            ("schmitt-oscillator.cir", "synth_artifacts", lambda raw: compile_profile(raw).frequency_hz),
            ("two-timer-oscillator.cir", "timer_pair_artifacts", lambda raw: 1 / compile_timer_pair(raw).period),
        )
        for name, branch, frequency in cases:
            source = (fixtures / name).read_bytes()
            for mount in ("", "/circuit2vult"):
                # Verify product dispatch and typed electrical parameters without a media preview.
                with self.subTest(name=name, mount=mount), patch(
                    "app." + branch, side_effect=lambda raw: {"frequency_hz": frequency(raw)}
                ) as typed:
                    reply = json.loads(self.upload(mount + "/circuit-graph", source))
                    typed.assert_called_once_with(source)
                    self.assertAlmostEqual(reply["frequency_hz"], frequency(source))

    def test_preserves_exact_bytes_lines_and_shared_native_labels(self):
        data=b"\xef\xbb\xbf\r\n"+RLC.replace(b"\n",b"\r\n")
        graph=read_kicad_style_spice(data)
        self.assertEqual(graph["native_spice"],{
            "format":"kicad_style_spice","source_sha256":sha256(data).hexdigest(),
            "ports":{"in":"/IN","out":"/OUT","return":"GND"},
        })
        r,l=graph["components"][1:]
        self.assertEqual(r["pins"][1]["node"],l["pins"][0]["node"])
        self.assertEqual(r["origin"]["pin_nets"]["2"],"Net-_L1-Pad1_")
        self.assertEqual(l["origin"]["pin_nets"]["1"],"Net-_L1-Pad1_")
        self.assertEqual(r["origin"]["line"],4)
        self.assertEqual(l["origin"]["line"],5)
        self.assertEqual(l["origin"]["value_label"],"100m")
        self.assertEqual(read_components(data),graph)

    def test_spice_milli_and_mega_semantics_are_unchanged(self):
        for raw,ohms in ((b"1M",1e-3),(b"1m",1e-3),(b"1Meg",1e6)):
            graph=read_kicad_style_spice(RC.replace(b"10k",raw))
            part=graph["components"][1]
            self.assertEqual(part["value"],ohms)
            self.assertEqual(part["origin"]["value_label"],raw.decode())

    def test_scientific_values_open_without_editing_native_input(self):
        original = RC.replace(b"100n", b"1e-7").replace(b"10k", b"1.0E+4")
        control = RC.replace(b"100n", b"0.0000001").replace(b"10k", b"10000")
        for mount in ("", "/circuit2vult"):
            with self.subTest(mount=mount):
                view = json.loads(self.upload(mount + "/circuit-graph", original))
                graph = view["graph"]
                self.assertEqual(graph["native_spice"]["source_sha256"], sha256(original).hexdigest())
                self.assertEqual([p["origin"]["value_label"] for p in graph["components"]],
                                 ["1e-7", "1.0E+4"])
                self.assertEqual([p["origin"]["line"] for p in graph["components"]], [2, 3])
                self.assertEqual([p["value"] for p in graph["components"]], [1e-7, 10000.0])
                self.assertEqual(view["netlist"], to_netlist(read_kicad_style_spice(control)))
                standard = self.upload(mount + "/convert", control)
                self.assertEqual(self.upload(mount + "/convert", original), standard)
                self.assertEqual(self.upload(mount + "/convert", view["netlist"].encode()), standard)

    def test_scientific_notation_does_not_enable_expressions_or_outsize_values(self):
        for value in (b"0e-7", b"-1e-7", b"1e-999", b"1e999", b"1e7k",
                      b"1e+2/4", b"{1e-7}", b"1e", b"1e-7\x00", b"1e-0000000007"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                read_kicad_style_spice(RC.replace(b"100n", value))

    def test_untrusted_envelope_cannot_fall_through_to_generic_parser(self):
        negatives=(
            RC.replace(b".end\n",b""),
            RC+b"R2 /IN /OUT 10k\n",
            RC+b".end\n",
            RC.replace(b"R1 /IN",b".ac dec 10 20 20000\nR1 /IN"),
            RC.replace(b"R1 /IN",b".netlist\nR1 /IN"),
            RC.replace(b"R1 /IN",b"+ R1 /IN"),
            RC.replace(b"10k",b"10k extra"),
            RC.replace(b"R1 /IN /OUT 10k",b"O1 __O1"),
            RC.replace(b"10k",b"10k\x00"),
            RC.replace(b"10k",b"1M\xce\xa9"),
            RC.replace(b"R1 /IN /OUT 10k",b"R1 /IN /OUT 0"),
            RC.replace(b"R1 /IN /OUT 10k",b"R1 /IN /IN 10k"),
            RC.replace(b"R1 /IN /OUT 10k",b"R1 /IN /OUT 10k\nr1 /IN /OUT 20k"),
            RC.replace(b"R1 /IN /OUT 10k",b"R1 /IN /OUT 10k\nR2 IN /OUT 20k"),
            RC.replace(b"R1 /IN /OUT 10k",b"R1 /IN /OUT 10k\nR2 /OUT 0 20k"),
            RLC.replace(b"L1 Net-_L1-Pad1_",b"L1 net-_L1-Pad1_"),
            RLC.replace(b"L1 Net-_L1-Pad1_",b"L1 Spare"),
            RC.replace(b"/IN",b"/AUDIO_IN"),
            RC.replace(b"10k",b"1"*600),
            RC+b"\n"*260,
        )
        for data in negatives:
            with self.subTest(data=data[:120]), self.assertRaises(ValueError):
                analyze_netlist(data)
        with self.assertRaisesRegex(ValueError,"64 KB"):
            read_kicad_style_spice(RC+b" "*65536)

    def test_http_routes_share_one_strict_grammar_and_keep_source_digest(self):
        with patch("app.subprocess.check_output",side_effect=AssertionError("No subprocess on import")):
            view=json.loads(self.upload("/circuit-graph",RLC))
            net=self.upload("/netlist",RLC).decode()
            vult=self.upload("/convert",RLC).decode()
            self.assertEqual(view["netlist"],net)
            self.assertEqual(view["graph"]["native_spice"]["source_sha256"],sha256(RLC).hexdigest())
            self.assertNotIn("Net-_L1-Pad1_",net)
            self.assertEqual(vult,analyze_netlist(RLC)["source"])
            self.assertEqual(vult,analyze_netlist(net.encode())["source"])
            invalid=RC.replace(b".end",b".ac dec 10 20 20000\n.end")
            for endpoint in ("/circuit-graph","/netlist","/convert","/analyze"):
                self.assertIn(b"Directive",self.upload(endpoint,invalid,422))
            self.assertIn(b"Import",self.upload("/wdf",RC,422))

    def test_does_not_enable_the_dialect_inside_markdown(self):
        # The existing plain Markdown grammar is not a second entry
        # point for the new importer or its origin metadata.
        markdown=b"```spice\n"+RC+b"```\n"
        with self.assertRaises(ValueError):
            analyze_netlist(markdown,markdown=True)
        ordinary=parse_text_netlist("R1 in out 10k\nC1 out 0 100n\n")
        self.assertNotIn("native_spice",ordinary)
        self.assertEqual(set(to_netlist(ordinary).splitlines()),
                         set(to_netlist(analyze_netlist(RC)["graph"]).splitlines()))
