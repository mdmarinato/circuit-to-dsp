import itertools
import json
from pathlib import Path
from unittest import TestCase
ROOT=Path(__file__).resolve().parents[1]
class Mixer2FitAllMasksTests(TestCase):
    def test_actual_finite_complement_and_idle_paths(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-mixer2-fit-all-masks-267.json").read_text())
        earlier=json.loads((ROOT/"database/source-revision-audits/len-mixer2-fit-holdout-266.json").read_text())
        old={tuple(v) for v in earlier["input_masks"]};new={tuple(v) for v in r["input_masks"]}
        self.assertFalse(old&new)
        self.assertEqual(old|new,set(itertools.product((False,True),repeat=6)))
        self.assertEqual((r["basis_cases"],r["AC_output_observations"]),(2304,36864))
        a=[v for v in r["results"] if v["active"]];i=[v for v in r["results"] if not v["active"]]
        self.assertEqual((len(a),len(i)),(1728,2880))
        self.assertTrue(all(v["pass_holdout"] for v in a+i))
        self.assertLess(max(v["max_gain_error_db"] for v in a),.000165)
        self.assertLess(max(v["max_phase_error_deg"] for v in a),.00656)
        self.assertFalse(r["refitted"])
        self.assertTrue(r["all_input_masks_covered_with_previous_receipt"])
        self.assertFalse(r["actual_detector_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
