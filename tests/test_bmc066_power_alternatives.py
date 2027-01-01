"""Validate both conflicting source alternatives without selecting either."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc066_power_alternatives import ROOT,LEDGER,INTAKE

class BMC066PowerAlternativeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc066-power-alternatives-886.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"e6d8d5d87a19348334fe67e95b43ecf0f5a6814f76bfcf4b4f081f86ed2f911a")
        r=json.loads(raw)
        self.assertEqual(r["connectivity_receipt_sha256"],sha256(LEDGER.read_bytes()).hexdigest())
        self.assertEqual(r["intake_receipt_sha256"],sha256(INTAKE.read_bytes()).hexdigest())
        self.assertEqual((len(r["rows"]),r["passes"]),(72,72))
        self.assertEqual({q["bypass_f"] for q in r["rows"]},{1e-8,1e-7})
        self.assertIsNone(r["actual_bypass_f"])
        self.assertFalse(r["actual_supply_and_package_coupling_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
