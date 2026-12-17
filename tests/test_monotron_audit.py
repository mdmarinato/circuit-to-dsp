from unittest import TestCase
from unittest.mock import patch

from circuit2dsp.monotron_audit import audit_monotron, touches, wire_segments


class MonotronAuditTests(TestCase):
    def statuses(self, audit):
        return {(pin["component"], pin["side"]): pin["status"] for pin in audit["terminals"]}

    def test_intact_branch_matches_all_six_terminals(self):
        audit = audit_monotron()
        self.assertEqual(set(self.statuses(audit).values()), {"verified"})
        self.assertEqual(
            audit["netlist"].splitlines()[1:-1],
            ["R71 in series 4.7k", "C21 series out 3300p", "R73 in out 5.6k", "RLOAD out 0 10k"],
        )

    def test_open_wire_splits_only_the_series_connection(self):
        audit = audit_monotron(open_wire=True)
        statuses = self.statuses(audit)
        self.assertEqual(
            {pin for pin, state in statuses.items() if state == "open"},
            {("R71", "right"), ("C21", "left")},
        )
        self.assertEqual(list(statuses.values()).count("verified"), 4)
        self.assertIsNone(audit["netlist"])

    def test_missing_terminal_is_pending(self):
        def without_lead(page, bounds):
            return (wire for wire in wire_segments(page, bounds) if not touches((630.75, 188.82), wire))

        with patch("circuit2dsp.monotron_audit.wire_segments", without_lead):
            audit = audit_monotron()
        self.assertEqual(self.statuses(audit)["R71", "left"], "pending")
        self.assertIsNone(audit["netlist"])

    def test_unintended_join_is_a_mismatch(self):
        def joined(page, bounds):
            yield from wire_segments(page, bounds)
            yield (630.75, 188.82), (640.14, 188.82)

        with patch("circuit2dsp.monotron_audit.wire_segments", joined):
            audit = audit_monotron()
        self.assertEqual(self.statuses(audit)["R71", "left"], "mismatch")
        self.assertEqual(self.statuses(audit)["R71", "right"], "mismatch")
        self.assertIsNone(audit["netlist"])

    def test_instrument_checks_feedback_connections(self):
        from pathlib import Path
        from circuit2dsp.inspection import inspect_drawing
        from circuit2dsp.monotron_audit import instrument_values

        pdf = Path(__file__).resolve().parents[1] / "examples/monotron_DELAY_sch.pdf"
        parts = inspect_drawing(pdf.read_bytes())["components"]
        values = instrument_values(parts)
        self.assertEqual(len(values), 64)
        self.assertEqual(values["R52"], 3300)
        self.assertEqual(values["VR6A"], 100000)
        self.assertEqual(values["R67"], 10000)
        self.assertAlmostEqual(values["C28"], 47e-9, places=14)
        self.assertAlmostEqual(values["C23"], 47e-9, places=14)
        self.assertEqual(values["R82"], 15000)
        self.assertEqual(values["R59"], 330000)
        self.assertAlmostEqual(values["C12"], 1e-6, places=14)
        self.assertAlmostEqual(values["C19"], 3.3e-9, places=14)
        self.assertEqual(values["R89"], 270000)
        for name, index in (
            ("C8", 0), ("C9", 0), ("F2", 1), ("R5", 0),
            ("F3", 1),
            ("F3", 2),
            ("R67", 1),
            ("R52", 1),
            ("R57", 1),
            ("R54", 0),
            ("R51", 0),
            ("R60", 0),
            ("IC5", 0), ("IC5", 1), ("IC5", 6), ("IC5", 7),
            ("C34", 0), ("C35", 1), ("C36", 0), ("C37", 0), ("C38", 1), ("R83", 1),
            ("IC5", 2),
            ("IC5", 5),
            ("IC5", 8),
            ("IC5", 13),
            ("IC5", 15),
            ("R80", 0),
            ("C28", 1),
            ("C23", 0),
            ("Q11", 1),
            ("Q12", 2),
            ("Q13", 1),
            ("C18", 0),
            ("C19", 1),
            ("C24", 0),
            ("C29", 1),
            ("R82", 0),
            ("R81", 1),
            ("C33", 0),
        ):
            with self.subTest(name=name):
                pin = next(c for c in parts if c.get("id") == name)["pins"][index]
                with patch.dict(pin, net="broken"), self.assertRaises(ValueError):
                    instrument_values(parts)
        jfet = next(c for c in parts if c.get("id") == "F3")
        with (
            patch.dict(jfet["pins"][1], net=jfet["pins"][2]["net"]),
            self.assertRaisesRegex(ValueError, "F3"),
        ):
            instrument_values(parts)
        package = next(c for c in parts if c.get("id") == "IC5")
        with patch.dict(package["pins"][15], role="1"), self.assertRaisesRegex(ValueError, "pin order"):
            instrument_values(parts)
        clamp = next(c for c in parts if c.get("id") == "IC4C")
        nets = {clamp["pins"][i]["net"] for i in (0, 2)}
        diode = next(
            c for c in parts if c["kind"] == "diode" and {p["net"] for p in c.get("pins", [])} == nets
        )
        with patch.dict(diode, pins=diode["pins"][::-1]), self.assertRaisesRegex(ValueError, "diodes"):
            instrument_values(parts)
        self.assertAlmostEqual(values["C44"], 330e-6)
        self.assertEqual(values["R64"], 470)
        link = next(c for c in parts if c.get("id") == "R86")
        original = link["pins"]
        link["pins"] = [{"net": "X1"}, {"net": "X2"}]
        with self.assertRaisesRegex(ValueError, "C43 to R86"):
            instrument_values(parts)
        link["pins"] = original
        self.assertAlmostEqual(values["C45"], 100e-12, places=16)
        cap = next(c for c in parts if c.get("id") == "C45")
        del cap["value_si"]
        with self.assertRaisesRegex(ValueError, "value for C45"):
            instrument_values(parts)
        cap["value_si"] = values["C45"]
        cap["pins"][0]["net"] = "unrelated"
        with self.assertRaisesRegex(ValueError, "feedback pair"):
            instrument_values(parts)

    def test_compiled_output_stages_match_ideal_ngspice(self):
        from ctypes.util import find_library
        import shutil
        from pathlib import Path
        import numpy as np
        from scripts.report_rc_fidelity import render_filter, FS
        from scripts.spice_decks import ac_responses

        root = Path(__file__).resolve().parents[1]
        if (
            not find_library("ngspice")
            or not shutil.which("node")
            or not (root / "node_modules/.bin/vultc").exists()
        ):
            self.skipTest("Install ngspice and Vult")
        model = (root / "web/references/monotron_delay.vult").read_text()
        freq = np.geomspace(20, 20000, 32)
        for name, rin, cin, rf, cf, cap, resistance, load in (
            (
                "headphones",
                68000,
                1e-6,
                68000,
                100e-12,
                330e-6,
                1 / (1 / 470 + 2 / 32),
                "R64 out 0 470\nRLEFT out 0 32\nRRIGHT out 0 32",
            ),
            ("speaker", 69000, 1e-8, 270000, 100e-12, 100e-6, 8, "RSPK out 0 8"),
        ):
            for loaded in (False, True):
                with self.subTest(name=name, loaded=loaded):
                    # Compare the linear stages with the limiter bypassed.
                    source = model.split("fun instrument")[0]
                    amp = f"amplifier(x, {rin}.0, {cin:.10e}, {rf}.0, {cf:.10e})"
                    result = f"loadedOutput({amp}, {cap:.10e}, {resistance:.12e})" if loaded else amp
                    source += f"fun filter_sample(x:real, setting:real) : real {{ return {result}; }}"
                    source += """
fun process(input:real) : real { return filter_sample(input,1.0); }
fun noteOn(note:int, velocity:int, channel:int) {}
fun noteOff(note:int, channel:int) {}
fun controlChange(control:int, value:int, channel:int) {}
"""
                    pin = "pin" if loaded else "out"
                    net = (
                        f".netlist\nC1 in a {cin}\nR1 a minus {rin}\nO1 {pin} minus 0\n"
                        f"R2 {pin} minus {rf}\nC2 {pin} minus {cf}\n"
                    )
                    if loaded:
                        net += f"C3 pin out {cap}\n{load}\n"
                    ref = np.array(ac_responses({name: net + ".end\n"}, freq)[name])
                    samples, _ = render_filter(source, np.r_[1.0, np.zeros(95999)])
                    angles = -2j * np.arctan(np.pi * freq[:, None] / FS)
                    measured = np.exp(angles * np.arange(len(samples))) @ samples
                    self.assertLess(max(abs(ref - measured)), 1e-6, name)
