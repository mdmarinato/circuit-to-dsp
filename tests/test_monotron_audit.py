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
        self.assertEqual(values["R89"], 270000)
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
        for name, rin, cin, rf, cf in (
            ("headphones", 68000, 1e-6, 68000, 100e-12),
            ("speaker", 69000, 1e-8, 270000, 100e-12),
        ):
            source = model.split("fun instrument")[0]
            source += f"fun filter_sample(x:real, setting:real) : real {{ return amplifier(x, {rin}.0, {cin:.10e}, {rf}.0, {cf:.10e}); }}"
            source += "\nfun process(input:real) : real { return filter_sample(input,1.0); }\nfun noteOn(note:int, velocity:int, channel:int) {}\nfun noteOff(note:int, channel:int) {}\nfun controlChange(control:int, value:int, channel:int) {}"
            net = f".netlist\nC1 in a {cin}\nR1 a minus {rin}\nO1 out minus 0\nR2 out minus {rf}\nC2 out minus {cf}\n.end\n"
            freq = np.geomspace(20, 20000, 32)
            ref = np.array(ac_responses({name: net}, freq)[name])
            samples, _ = render_filter(source, np.r_[1.0, np.zeros(95999)])
            measured = (
                np.exp(-2j * np.arctan(np.pi * freq[:, None] / FS) * np.arange(len(samples))) @ samples
            )
            self.assertLess(max(abs(ref - measured)), 1e-6, name)
