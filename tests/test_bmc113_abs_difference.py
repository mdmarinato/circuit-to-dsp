"""Literal half magnitude and diode-transition refusals, not normalized to prose."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc113_abs_difference import ROOT,reference,deck
class BMC113AbsDifferenceTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc113-abs-difference-1022.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"998e66c6dfc67c14acbf0b22422f6446d62f2d680096daef9d29e8fcc9bdb136")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"],r["exact_tie_refusals"]),(36,36,6))
        self.assertEqual((r["ideal_literal_gain"],r["source_prose_gain"]),(.5,1.))
        for q in r["rows"]:
            w=reference(q["imposed_difference_v"],q["imposed_diode_drop_v"],q["load_ohm"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(q["actual"],w)),r["limit_v_or_a"])
            self.assertLess(q["ideal_half_error_v"],q["prose_unity_absolute_error_v"])
        with self.assertRaises(ValueError):deck(0,.5,10000)
        self.assertFalse(r["actual_diode_transfer_and_device_qualified"])
