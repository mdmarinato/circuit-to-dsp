"""Translated candidate AC must preserve gain-dependent refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc101_candidate_ac import ROOT,TL074_SHA,DB_LIMIT,PHASE_LIMIT

class BMC101CandidateAcTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc101-candidate-ac-907.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"49713719ca8b4fd6050ae209c3d7c40424d39eda453004bf5aad9dfb598b8c85")
        r=json.loads(raw)
        self.assertEqual(r["candidate_model_sha256"],TL074_SHA)
        self.assertEqual((len(r["rows"]),r["passes"],r["observation_count"],r["observation_passes"]),(280,176,1120,824))
        self.assertEqual((r["limits"]["db"],r["limits"]["phase_deg"]),(DB_LIMIT,PHASE_LIMIT))
        self.assertEqual(sum(not q["pass"]for q in r["rows"]),104)
        self.assertFalse(r["native_POLY_engine_qualified"])
        self.assertFalse(r["actual_capsule_opamp_power_diode_states_and_hardware_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
