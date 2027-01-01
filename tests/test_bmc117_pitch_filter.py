"""Both source filter capacitors remain independently observable."""
import json
from unittest import TestCase
from scripts.check_bmc117_pitch_filter import ROOT,CASES,ref
class BMC117PitchFilterTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc117-pitch-filter-1102.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"]),(60,60))
        for q in r["rows"]:
            w=ref(q["hz"],*CASES[q["case"]])
            self.assertLessEqual(max(abs(complex(*a)-b)for a,b in zip(q["actual"],w)),r["limit"])
        self.assertGreater(r["mutation_without_active_max_error_v_per_v"],.8)
        self.assertGreater(r["mutation_without_passive_max_error_v_per_v"],.08)
        self.assertFalse(r["actual_TL074_diode_capacitance_ADC_sampling_and_firmware_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
