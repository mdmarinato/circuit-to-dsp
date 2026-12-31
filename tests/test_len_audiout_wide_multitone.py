import json
from pathlib import Path
from unittest import TestCase
ROOT=Path(__file__).resolve().parents[1]


class AudioutWideMultitoneTests(TestCase):
    def test_actual_sustained_mapping_and_idle_native_refusal(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-audiout-wide-multitone-293.json").read_text())
        self.assertEqual(r["rate"],384000)
        self.assertEqual(len(r["rows"]),48)
        a=[v for v in r["rows"] if v["active"]];i=[v for v in r["rows"] if not v["active"]]
        self.assertEqual((len(a),len(i)),(24,24))
        for name,n in (("native_float",20),("wide_float_literals",24),("wide_decimal_literals",24)):
            self.assertEqual(sum(v[name+"_nominal"]["pass"] for v in a),14)
            self.assertTrue(all(v[name+"_mapped"]["pass"] for v in a))
            self.assertEqual(sum(v[name+"_mapped"]["pass"] for v in i),n)
        self.assertTrue(r["reset_exact"])
        self.assertFalse(r["refit"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
