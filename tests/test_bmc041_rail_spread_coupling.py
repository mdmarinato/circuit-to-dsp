"""Verify measured rail ripple including the loaded spread divider."""
import json
from hashlib import sha256
from unittest import TestCase
import numpy as np
from scripts.check_bmc041_rail_spread_coupling import ROOT,reference,deck,LIMIT

class BMC041RailCouplingTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc041-rail-spread-795.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"627116467404d11328e689adf195b85520fdf27004e425703ddb5403b4b7d40d")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(240,240))
        for row in r["rows"]:
            want=reference(row["electrical_fractions"],row["external_ripple_v"],row["imposed_rail_load_each_ohm"],row["frequency_hz"])
            actual=np.asarray([complex(*v)for v in row["actual"]])
            self.assertLessEqual(max(abs(actual-want)),LIMIT)
            if row["external_ripple_v"][0]==0:self.assertLess(max(abs(actual[2:])),1e-12)
        self.assertGreater(r["omitted_positive_bypass_error_v_per_v"],0.00049)
        self.assertFalse(r["actual_device_PSRR_current_draw_and_ESR_qualified"])
    def test_component_count(self):
        d=deck((.25,.25),(1,0),1000)
        self.assertEqual(d.count("Cbypass"),6)
        self.assertEqual(deck((.25,.25),(1,0),1000,mutant=True).count("Cbypass"),5)
        self.assertIn("Rfilterp extp rail 10",d)
