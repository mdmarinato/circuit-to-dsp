import collections,json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc049_mixer_candidate_ac import ROOT,PRIOR,compare,TL072_SHA,TL074_SHA


class BMC049MixerCandidateACTest(TestCase):
    def test_receipt_preserves_actual_candidate_refusals(self):
        raw=(ROOT/"database/source-revision-audits/bmc049-mixer-candidate-ac-692.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f1c11415af9f36d573d4fd6394f6cc38bab4191965f244f099867102dc761774")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual(r["manufacturer_model_sha256"],{"TL074":TL074_SHA,"TL072":TL072_SHA})
        self.assertEqual((r["cases"],r["passes"],r["observation_passes"]),(672,468,4248))
        self.assertEqual((r["null_observations"],r["null_passes"]),(2968,2968))
        self.assertEqual(collections.Counter(x["frequency_Hz"] for x in r["rows"] if not x["pass"]),{20000.:68,40000.:68,60000.:68})
        for row in r["rows"]:
            actual=[complex(*x) for x in row["measured_complex"]]
            ideal=[complex(*x) for x in row["ideal_complex"]]
            self.assertEqual([compare(a,b)["pass"] for a,b in zip(actual,ideal)],[c["pass"] for c in row["checks"]])
            self.assertEqual(all(c["pass"] for c in row["checks"]),row["pass"])
        self.assertFalse(r["actual_device_grade_supply_network_and_pot_orientation_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
