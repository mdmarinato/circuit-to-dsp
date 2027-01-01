import json
from pathlib import Path
from unittest import TestCase
from scripts.check_bmc076_compiled import measure


class Compiled(TestCase):
    def test_ternary_masks_from_both_hosts(self):
        r = measure()
        self.assertEqual(r["joint_masks_per_host"], 486)
        self.assertEqual(r["hosts"]["js"], r["hosts"]["native"])
        self.assertEqual(r, json.loads(Path("database/source-revision-audits/bmc076-compiled-1183.json").read_text()))
