"""Authored linearized transient retains two original numerical refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc109_generic_pair_pulse import ROOT
class BMC109GenericPulseTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc109-generic-pair-pulse-1015.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"93108db427edb7a7f940d5c2ee846c67a41fa120d98f436db6f3370494993ccd")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(6,4))
        self.assertEqual(sum(not q["pass"]for q in r["rows"]),2)
        for q in r["rows"]:
            self.assertEqual(q["pass"],q["max_error_v"]<=r["limit_v"])
        self.assertFalse(r["actual_transistor_charge_storage_and_amplifier_dynamics_qualified"])
