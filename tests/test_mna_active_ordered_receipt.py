"""Ordered receipt must bind the explicitly selected source, not the old source."""
from copy import deepcopy
from pathlib import Path
import shutil
import unittest

from scripts import check_mna_active_two_word as pair
from scripts.verify_mna_active_receipt import verify,SCOPE

ROOT=Path(__file__).resolve().parents[1]


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class OrderedReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report=pair.run(ordered=True)

    def test_ordered_result_preserves_incomplete_status(self):
        self.assertEqual(verify(self.report,ordered=True),{"verified":True,"status":"incomplete",
                         "population":6,"js_qualified":6,"fully_qualified":3,"remeasured":False})

    def test_explicit_mode_and_source_binding(self):
        with self.assertRaises(ValueError):
            verify(self.report)
        bad=deepcopy(self.report)
        bad["scope"]=SCOPE
        bad["js_qualified"]=6
        for row in bad["cases"]:
            row["js_qualified"]=True
        with self.assertRaisesRegex(ValueError,"source"):
            verify(bad)
        bad=deepcopy(self.report)
        bad["cases"][0]["probes"]["node:a"]["source_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"source"):
            verify(bad,ordered=True)

    def test_incomplete_cannot_be_promoted(self):
        bad=deepcopy(self.report)
        bad["cases"][2]["probes"]["node:raw"]["native_passed"]=True
        with self.assertRaisesRegex(ValueError,"pass flag"):
            verify(bad,ordered=True)
        bad=deepcopy(self.report)
        bad["cases"].pop()
        with self.assertRaises(ValueError):
            verify(bad,ordered=True)
