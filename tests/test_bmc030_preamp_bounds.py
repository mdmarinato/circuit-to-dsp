"""High gain necessary rail bounds and retained refused operating points."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc030_preamp_bounds import ROOT,LIMIT

class BMC030PreampBoundsTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc030-preamp-bounds-857.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"e1ae0bdf1f811181e4d1e85dbc4165e9749d6942a24a521a53b223805a36e883")
        r=json.loads(raw)
        self.assertEqual((r["tested"],r["passes"],r["necessary_rail_refusals"]),(192,192,96))
        self.assertFalse(r["actual_TL074_headroom_or_clipping_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        for row in r["rows"]:
            if row["status"]=="refused_necessary_rail_bound":
                self.assertGreaterEqual(row["ideal_internal_peak_v"],row["forced_rail_peak_v"])
                self.assertNotIn("pass_all",row)
            else:
                self.assertLess(row["ideal_internal_peak_v"],row["forced_rail_peak_v"])
                self.assertLessEqual(row["max_error_v"],LIMIT)
