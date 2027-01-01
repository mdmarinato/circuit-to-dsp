"""Holdout compiled hosts independently compared with transient SPICE."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc101_joined_host_holdouts import ROOT,CASES

class BMC101JoinedHostHoldoutsTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc101-joined-host-holdouts-904.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"c1c7a1c13c68e01a952ea1bb66b679452f8e7c0d219a76cac86ed49481c33409")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"],r["scalar_observations_per_host"]),(6,6,98304))
        self.assertEqual({tuple(q["case"]) for q in r["rows"]},set(CASES))
        self.assertEqual(r["previous_compiled_receipt_sha256"],sha256((ROOT/"database/source-revision-audits/bmc101-joined-vult-903.json").read_bytes()).hexdigest())
        self.assertTrue(all(q["all_pass"] for q in r["rows"]))
        self.assertFalse(r["actual_hardware_or_plugin_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
