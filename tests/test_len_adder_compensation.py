"""An actual compensation capacitor must not silently disappear or move."""
import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_adder_signal_reference import deck
from scripts.check_len_adder_compensation import moved_cap

ROOT=Path(__file__).resolve().parents[1]

class AdderCompensationTests(TestCase):
    def test_mutations_change_only_explicit_cap_record(self):
        a=deck("M74","M72",(True,)*6,1,12)
        b=moved_cap(a)
        for i in (1,2):
            self.assertIn(f"CCOMP{i} raw{i} inv{i} 5.6p",a)
            self.assertIn(f"CCOMP{i} out{i} inv{i} 5.6p",b)
            self.assertIn(f"RF{i} out{i} inv{i} 10k",a)
            self.assertIn(f"RF{i} out{i} inv{i} 10k",b)
        with self.assertRaises(ValueError):moved_cap(b)

    def test_actual_controls_distinguish_original(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-compensation-203.json").read_text())
        self.assertEqual(r["AC_output_observations"],168)
        self.assertEqual(len(r["results"]),8)
        for x in r["results"]:
            threshold=.8 if x["control"]=="omitted" else .02
            self.assertGreater(x["max_phase_difference_deg"],threshold)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
