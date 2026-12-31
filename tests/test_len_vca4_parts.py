"""Pinned primary SSI2164 document, not actual chip gain/model certification."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vca4_parts import ROOT,DOC_SHA,DOC_URL,ROLES,SSI

class LenVCA4PartsTests(TestCase):
    def test_primary_chip_source_boundary(self):
        raw=(ROOT/"database/source-revision-audits/len-vca4-parts-485.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"91d4c3270f5268a719b0aee4f078d2277726d953240a661d6e8baef7db79402b")
        d=json.loads(raw)
        self.assertEqual(d["datasheet_sha256"],DOC_SHA)
        self.assertEqual(d["datasheet_url"],DOC_URL)
        self.assertEqual(len(d["pin_roles"]),16)
        for v in d["pin_roles"]:
            self.assertEqual(v["manufacturer_role"],ROLES[v["pin"]])
            self.assertEqual(v["source_net"],SSI[v["pin"]])
        self.assertEqual(d["manufacturer_gain_range_db"],[-100,20])
        self.assertFalse(d["mode_current_measured"])
        self.assertFalse(d["actual_SSI2164_spice_model_obtained"])
        self.assertFalse(d["whole_circuit_DSP_qualified"])
