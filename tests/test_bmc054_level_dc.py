"""Loaded level track must not be replaced by an unloaded multiplier."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc054_level_dc import ROOT,reference

class BMC054LevelTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc054-level-dc-911.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"bbd6562273e89f1ba4cfe1b6bffe543614a82e5ed912f9cf7b0cc5438a78c38e")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(45,45))
        self.assertEqual(r["visible_source_receipt_sha256"],sha256((ROOT/"database/source-revision-audits/bmc054-visible-connectivity-910.json").read_bytes()).hexdigest())
        self.assertGreater(r["midpoint_unloaded_assumption_error_v"],.49)
        self.assertAlmostEqual(reference(.5,0,5.)[1],2.,places=8)
        self.assertFalse(r["actual_pot_taper_source_TL074_headroom_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
