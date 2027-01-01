"""Gate threshold reference without assuming fitted taper or comparator state."""
import itertools
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc075_gate_reference import ROOT,PRIOR,RAILS,FRACTIONS,LOADS,reference


class BMC075GateReferenceTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc075-gate-reference-742.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"fb2d594049e19c9ee31c6bebe637b49285f875f40cb6ad202a487fdf581a7127")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual(r["passes"],54)
        self.assertEqual({(x["forced_rail_v"],x["electrical_fraction"],x["hypothetical_comp_input_ohm"])for x in r["rows"]},
                         set(itertools.product(RAILS,FRACTIONS,LOADS)))
        for row in r["rows"]:
            want=reference(row["forced_rail_v"],row["electrical_fraction"],row["hypothetical_comp_input_ohm"])
            self.assertEqual(row["expected"],want)
            self.assertLessEqual(max(abs(a-b)for a,b in zip(row["actual"],want)),r["limit"])
        self.assertAlmostEqual(r["nominal_open_loaded_threshold_range_v"][1],120/11)
        self.assertGreater(r["missing_feed_mutant_error_v"],1.)
        self.assertFalse(r["actual_gate_comparator_output_and_taper_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
