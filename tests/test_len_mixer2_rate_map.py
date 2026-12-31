import json
from pathlib import Path
from unittest import TestCase
ROOT=Path(__file__).resolve().parents[1]
class Mixer2RateMapTests(TestCase):
    def test_actual_nominal_reference_against_frozen_mapping_rates(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-mixer2-rate-map-269.json").read_text())
        self.assertEqual((r["basis_cases"],r["actual_AC_output_observations"]),(48,672))
        for rate,count in ((384000,384),(768000,468),(1536000,480),(3072000,492),(6144000,504)):
            a=[v for v in r["results"] if v["rate"]==rate]
            self.assertEqual(len(a),72)
            self.assertEqual(sum(v["observations"] for v in a),504)
            self.assertEqual(sum(v["passed"] for v in a),count)
            self.assertEqual(sum(len(v["refused_hz"]) for v in a),504-count)
        self.assertFalse(r["compiled_host_qualified"])
        self.assertFalse(r["actual_detector_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
