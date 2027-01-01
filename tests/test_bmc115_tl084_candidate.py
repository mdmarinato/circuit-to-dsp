"""Keep historical and current GBW candidate conditions distinct."""
import json
from unittest import TestCase
from scripts.check_bmc115_tl084_candidate import ROOT,SHA,PINS
class BMC115TL084CandidateTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc115-tl084-candidate-1078.json").read_text())
        self.assertEqual(r["candidate_sha256"],SHA)
        self.assertEqual(r["candidate_pin_roles"],{str(k):v for k,v in PINS.items()})
        self.assertEqual((r["board_label"],r["candidate_PDIP_N_orderables"]),("TL084P",["TL084CN","TL084IN"]))
        self.assertEqual((r["document_revision_history_prior_non_NS_PS_M_GBW_MHz"],r["documented_TYP_GBW_MHz_current_PDIP_candidate"]),(3,5.25))
        self.assertAlmostEqual(r["conditional_noise_gain_101_nominal_one_pole_bandwidth_hz"]["3MHz"],3e6/101)
        self.assertFalse(r["actual_installed_manufacturer_suffix_bandwidth_and_12v_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
