"""Check nominal and optional trim branches with the visible grounded wiper."""
import json
import itertools
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc094_trim_rheostat import ROOT, PRIOR, TRIMS, FRACTIONS, SOURCE_R, LEVELS, reference


class BMC094TrimRheostatTest(TestCase):
    def test_receipt(self):
        raw = (ROOT / "database/source-revision-audits/bmc094-trim-rheostat-710.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "b12489763fdbe3989a14b8fbdab676a4d0f6a611d5f95296565018eb1f1878e2")
        r = json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"], PRIOR)
        self.assertEqual(r["passes"], 108)
        self.assertEqual({(x["trim_total_ohm"],x["electrical_fraction"],x["source_resistance_ohm"],x["input_v"]) for x in r["rows"]},
                         set(itertools.product(TRIMS,FRACTIONS,SOURCE_R,LEVELS)))
        for row in r["rows"]:
            target = reference(row["trim_total_ohm"],row["electrical_fraction"],row["source_resistance_ohm"],row["input_v"])
            self.assertEqual(row["expected"], target)
            self.assertLessEqual(max(abs(a-b) for a,b in zip(row["actual"][:4],target[:4])), r["voltage_limit_v"])
            self.assertLessEqual(abs(row["actual"][-1]-target[-1]), r["current_limit_a"])
        self.assertGreater(r["wrong_three_terminal_pot_error_v"], .1)
        self.assertFalse(r["fitted_trim_and_calibration_qualified"])
        self.assertFalse(r["actual_TL084_qualified"])
        self.assertFalse(r["external_AC_coupled_output_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
