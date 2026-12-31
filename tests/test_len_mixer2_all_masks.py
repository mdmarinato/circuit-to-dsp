import itertools
import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_mixer2_all_masks import ADDITIONAL,core

ROOT=Path(__file__).resolve().parents[1]

class Mixer2AllMasksTests(TestCase):
    def test_actual_complement_covers_every_six_input_mask(self):
        a=json.loads((ROOT/"database/source-revision-audits/len-mixer2-all-masks-262.json").read_text())
        b=json.loads((ROOT/"database/source-revision-audits/len-mixer2-ideal-259.json").read_text())
        self.assertEqual((a["basis_cases"],a["AC_probe_observations"],a["passed"]),(1152,48384,1152))
        self.assertEqual((b["basis_cases"],b["AC_probe_observations"],b["passed"]),(384,16128,384))
        first={tuple(v) for v in b["input_masks"]};last={tuple(v) for v in a["additional_input_masks"]}
        self.assertFalse(first&last)
        self.assertEqual(first|last,set(itertools.product((False,True),repeat=6)))
        self.assertEqual(last,set(ADDITIONAL))
        self.assertLess(a["max_error_v"],3e-8)
        self.assertTrue(a["all_input_masks_covered_with_previous_receipt"])
        self.assertFalse(a["actual_indicator_qualified"])
        self.assertFalse(a["whole_circuit_DSP_qualified"])
        with self.assertRaises(ValueError):core.deck((True,)*5,True,core.FRACTIONS[0],0)
