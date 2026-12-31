import json
from pathlib import Path
from unittest import TestCase
ROOT=Path(__file__).resolve().parents[1]


class AudioutWideCommonTests(TestCase):
    def test_actual_native_and_widened_selected_precision(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-audiout-wide-common-292.json").read_text())
        prior=json.loads((ROOT/"database/source-revision-audits/len-audiout-extended-tail-291.json").read_text())
        expected={48000:(46,46,48),384000:(48,56,56)}
        for h in r["hosts"]:
            f=h["rate"];n=h["samples"]
            a=[v for v in r["observations"] if v["rate"]==f]
            b=[v for v in prior["observations"] if v["rate"]==f and v["samples"]==n]
            self.assertEqual(len(a),len(b))
            for x,y in zip(a,b):
                self.assertEqual(x["native_float"],y["native"])
                self.assertEqual(x["wide_decimal_literals"],y["JS"])
            self.assertEqual(tuple(sum(v[k]["pass"] for v in a) for k in ("native_float","wide_float_literals","wide_decimal_literals")),expected[f])
        self.assertFalse(r["refit"])
        self.assertFalse(r["actual_lm4808_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
