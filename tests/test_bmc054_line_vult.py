"""Two line outputs stay distinct across four-input compiled hosts."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc054_line_vult import ROOT

class BMC054LineVultTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc054-line-vult-914.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"4920e71c1996b80ea055ed77bc54fa181263fe7c068439166e27723d39c81ddb")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["js_passes"],r["native_passes"],r["scalar_comparisons_per_host"]),(5,5,5,40960))
        self.assertTrue(all(len(q["spice_basis"])==4 and all(len(x)==2 for x in q["spice_basis"])for q in r["rows"]))
        self.assertFalse(r["actual_TL074_headphone_or_plugin_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
