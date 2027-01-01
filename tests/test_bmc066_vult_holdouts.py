"""Independent SPICE basis holdout receipt for both compiled hosts."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc066_vult_holdouts import ROOT,HOLDOUTS,MASKS

class BMC066VultHoldoutTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc066-vult-holdouts-887.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"059ee2c87ec930054a16ac563cb88814aa68b1bd5c01c484f7308ab22024d3d9")
        r=json.loads(raw)
        self.assertEqual((r["js_passes"],r["native_passes"],r["scalar_comparisons_per_host"]),(8,8,196608))
        self.assertEqual({tuple(q["mask"]) for q in r["rows"]},set(MASKS))
        self.assertEqual({(tuple(q["source_ohm"]),tuple(q["loads_ohm"])) for q in r["rows"]},set(HOLDOUTS))
        self.assertTrue(all(q["js_pass"] and q["native_pass"] and len(q["spice_basis"])==2 and all(len(x)==6 for x in q["spice_basis"]) for q in r["rows"]))
        self.assertFalse(r["dynamic_TL072_supply_plugin_or_hardware_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
