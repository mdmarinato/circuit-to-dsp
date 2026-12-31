"""Original VCO DRC diagnostics retain actual failures and ignored checks."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vco2131_drc import ROOT,REVISION


class LenVCO2131DRCTests(TestCase):
    def test_original_drc_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-vco2131-drc-509.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"1724b580cb40d7ace0e032d328a81c6d7244a14ac117365d9d11d7ee9a1ce453")
        d=json.loads(raw);r=d["result"]
        self.assertEqual(d["source_revision"],REVISION)
        self.assertEqual(r["exit_code"],5)
        self.assertEqual([r["groups"][k]["count"] for k in ("violations","unconnected_items","schematic_parity")],[125,30,208])
        self.assertIn({"type":"starved_thermal","severity":"error","count":2},r["groups"]["violations"]["types"])
        self.assertIn({"type":"net_conflict","severity":"warning","count":106},r["groups"]["schematic_parity"]["types"])
        self.assertEqual(len(r["ignored_checks"]),6)
        self.assertFalse(r["copper_certified"])
        self.assertFalse(d["source_certified"])
        self.assertFalse(d["whole_circuit_DSP_qualified"])
        self.assertEqual(d["physical_fidelity"],"not_run")
