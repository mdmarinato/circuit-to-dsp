"""Frozen mathematical fit feasibility: higher rates do not imply actual oversampling."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_filter2_high_rate_fit import ROOT, RATES, measure
from scripts.check_len_filter2_output_fit import ORDERS, LIMITS


class Filter2HighRateFitTests(TestCase):
    def test_frozen_full_population_and_no_promoted_refusals(self):
        raw = (ROOT / "database/source-revision-audits/len-filter2-high-rate-fit-424.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "5cb9c7c73260ff34c536992271269861276e744a53c6743791e942488482a232")
        report = json.loads(raw)
        self.assertEqual(report["rates_hz"], list(RATES))
        self.assertEqual(len(report["rows"]), 24*len(RATES)*len(ORDERS))
        self.assertEqual(report["limits_db_deg"], list(LIMITS))
        self.assertEqual([v["any_order_conditions"] for v in report["prior_counts"]], [0,0,0,4])
        self.assertEqual([v["any_order_conditions"] for v in report["higher_rate_counts"]], [0,8,16,24])
        self.assertTrue(report["original_lower_rate_refusals_retained"])
        for flag in ("actual_resampling_qualified", "compiled_DSP_qualified", "whole_circuit_DSP_qualified"):
            self.assertFalse(report[flag])
        self.assertEqual(report["physical_fidelity"], "not_run")
        for row in report["rows"]:
            if row["two_holdouts_pass"]:
                self.assertEqual(row["fit"]["status"], "fit")
                for k in ("holdout1", "holdout2"):
                    self.assertLessEqual(row[k]["max_db"], LIMITS[0])
                    self.assertLessEqual(row[k]["max_deg"], LIMITS[1])

    def test_recompute_same_population_and_counts(self):
        r = measure()
        self.assertEqual([v["order_5_6_conditions"] for v in r["higher_rate_counts"]], [0,8,16,24])
        n = {(row["rate_hz"],row["channel"],row["mode"],row["frequency_resistance_fraction"],
              row["Q_resistance_fraction"],tuple(row["order"])) for row in r["rows"]}
        self.assertEqual(len(n), len(r["rows"]))
