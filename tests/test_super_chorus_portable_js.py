"""Independent JavaScript portable route matches exact archived heldout traces."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_chorus_portable_js import ROOT,PROFILES,FRAMES
class SuperChorusPortableJSTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-chorus-portable-js-813.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"4e99df444ecb86f810ccceec0a5e2de64d5b7d030072c124e6e6934e1f45d3f1")
        r=json.loads(raw)
        self.assertEqual((r["scalar_comparisons"],r["matches"],r["byte_identical_profiles"]),(1464000,1464000,6))
        self.assertEqual([tuple(x["profile"])for x in r["rows"]],list(PROFILES))
        cpp=json.loads((ROOT/"database/source-revision-audits/super-chorus-portable-cpp-812.json").read_bytes())
        for x,y in zip(r["rows"],cpp["rows"]):
            self.assertEqual(x["matches_by_probe"],[FRAMES]*8)
            self.assertEqual(x["portable_trace_sha256"],x["ELF_trace_sha256"])
            self.assertEqual(x["portable_trace_sha256"],y["portable_trace_sha256"])
        self.assertTrue(r["outside_input_refused"])
        self.assertFalse(r["browser_callback_or_realtime_qualified"])
