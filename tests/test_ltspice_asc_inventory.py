"""Inspect available declarations without implying a simulator can resolve them."""

from hashlib import sha256
import unittest

from circuit2dsp.ltspice_asc_inventory import inventory

DRAWING = (
    "Version 4\r\nSHEET 1 880 680\r\n"
    "SYMBOL library\\gain cell 48 96 R0\r\nSYMATTR InstName X1\r\n"
    "SYMATTR Prefix X\r\nSYMATTR Value GainCell\r\n"
    "TEXT 10 20 Left 2 !.SUBCKT gaincell a b\\n.include ../private.lib\\n.ENDS\r\n"
    "TEXT 0 0 Left 2 ;.SUBCKT not_a_declaration a b\r\n"
    "TEXT 0 10 Left 2 ;10 µF\r\n"
).encode("cp1252")


WITH_WAVE = DRAWING + (
    'TEXT 0 30 Left 2 !.WaVe "private path.wav" 16 44.1k V(out)\\n'
    '.wave another-private.wav 16 44.1k V(in)\r\n'
    'TEXT 0 50 Left 2 ;.wave not-active.wav 16 44.1k V(out)\r\n'
).encode()


class LtspiceInventoryTest(unittest.TestCase):
    def test_source_and_metadata_stay_separate_from_connectivity(self):
        r = inventory(DRAWING)
        self.assertEqual(r["encoding"], "Windows-1252 fallback")
        self.assertEqual(r["source_sha256"], sha256(DRAWING).hexdigest())
        self.assertEqual(r["symbol_counts"], {"library\\gain cell": 1})
        self.assertEqual(r["explicit_x_instances"][0]["unique_name_matches"], ["gaincell"])
        self.assertEqual(r["embedded_subcircuit_declarations"], [
            {"name": "gaincell", "line": 7, "text_line": 1, "declared_port_count": 2},
        ])
        self.assertEqual(r["external_file_reference_directives"], [
            {"directive": "include", "line": 7, "text_line": 2},
        ])
        self.assertNotIn("private.lib", repr(r))
        for key in ("symbol_definitions_loaded", "model_libraries_loaded", "connectivity_verified",
                    "simulation_executed", "export_ready"):
            self.assertIs(r[key], False)

    def test_unknown_and_duplicate_declarations_are_not_marked_as_unique(self):
        duplicate = DRAWING.replace(b"\\n.ENDS", b"\\n.ENDS\\n.SUBCKT GainCell a b\\n.ENDS")
        explicit = inventory(duplicate)["explicit_x_instances"][0]
        self.assertEqual(explicit["unique_name_matches"], [])
        self.assertEqual(explicit["duplicate_name_matches"], ["gaincell"])
        omitted = inventory(DRAWING.replace(b"SYMATTR Value GainCell\r\n", b""))
        self.assertEqual(omitted["explicit_x_instances"][0]["literal_candidates"], {})

    def test_malformed_input_is_refused_without_guessing(self):
        for raw in (b"* not ASC\n.end", DRAWING.replace(b"R0", b"R45"),
                    DRAWING.replace(b"SYMATTR Prefix X", b"SYMATTR Prefix X\r\nSYMATTR prefix R"),
                    DRAWING.replace(b"Version 4", b"Version 4\x00"),
                    DRAWING.replace(b";10 ", b";10 \x1d")):
            with self.subTest(raw=raw[:60]), self.assertRaises(ValueError):
                inventory(raw)


class LtspiceStudioTest(unittest.TestCase):
    def test_http_inspects_only_and_does_not_disclose_directive_arguments(self):
        from http.client import HTTPConnection
        from http.server import HTTPServer
        import json
        from threading import Thread
        from unittest.mock import patch

        from app import ConverterHandler

        with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()

            def post(route, content):
                connection = HTTPConnection("127.0.0.1", server.server_port, timeout=5)
                try:
                    connection.request("POST", route, content,
                                       {"Content-Type": "application/vnd.ltspice.asc"})
                    response = connection.getresponse()
                    return response.status, response.read()
                finally:
                    connection.close()

            try:
                with patch("app.analyze_netlist", side_effect=AssertionError("No conversion")), \
                        patch("app.synth_artifacts", side_effect=AssertionError("No media")):
                    for mount in ("", "/circuit2vult"):
                        with self.subTest(mount=mount):
                            status, raw = post(mount + "/circuit-graph", DRAWING)
                            self.assertEqual(status, 200, raw)
                            self.assertNotIn(b"private.lib", raw)
                            self.assertNotIn(b"gaincell", raw)
                            decoded = json.loads(raw)
                            self.assertEqual(decoded["kind"], "ltspice_asc_inspection")
                            self.assertEqual(set(decoded), {"kind", "message", "inspection"})
                            report = decoded["inspection"]
                            self.assertEqual(report["source_sha256"], sha256(DRAWING).hexdigest())
                            self.assertEqual(report["file_reference_directives"], 1)
                            self.assertEqual(report["embedded_subcircuits"], 1)
                            self.assertNotIn("wave_output_directives", report)
                            wave_status, wave_raw = post(mount + "/circuit-graph", WITH_WAVE)
                            self.assertEqual(wave_status, 200, wave_raw)
                            self.assertNotIn(b".wav", wave_raw.lower())
                            self.assertNotIn(b"private", wave_raw.lower())
                            wave_report = json.loads(wave_raw)
                            self.assertIn("Waveform output commands were not run", wave_report["message"])
                            self.assertEqual(wave_report["inspection"]["wave_output_directives"], 2)
                            self.assertFalse(wave_report["inspection"]["simulation_executed"])
                            self.assertFalse(wave_report["inspection"]["export_ready"])
                            for key in ("simulation_executed", "export_ready", "connectivity_verified",
                                        "symbol_definitions_loaded", "model_libraries_loaded"):
                                self.assertIs(report[key], False)
                            for route in ("/wdf", "/convert", "/analyze", "/netlist"):
                                self.assertEqual(post(mount + route, DRAWING)[0], 422)
                            self.assertEqual(post(mount + "/circuit-graph", DRAWING + b"\0")[0], 422)
            finally:
                server.shutdown()
                thread.join(5)
