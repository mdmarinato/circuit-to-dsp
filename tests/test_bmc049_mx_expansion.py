"""Preserve the two-board wiring boundary and overload refusals."""
import itertools
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc049_mx_expansion import (
    ROOT, PRIOR, FRACTIONS, INPUTS, SOURCE_R, LOADS, V_LIMIT, I_LIMIT, reference,
)


class BMC049MXExpansionTest(TestCase):
    def test_receipt_and_guards(self):
        raw = (ROOT / "database/source-revision-audits/bmc049-mx-expansion-704.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "a434bddd13567a2827a59de918cf086900c8ef0f07dfb8e7121b17680c75f1c0")
        r = json.loads(raw)
        self.assertEqual(r["single_board_receipt_sha256"], PRIOR)
        self.assertEqual((r["cell_count"], r["receiver_mixer_count"]), (10, 1))
        self.assertEqual(r["donor_fifth_cell_uses_TL072_half"], [6, 5, 7])
        self.assertFalse(r["out_to_out_connection"])
        self.assertEqual(r["numeric_passes"], 216)
        self.assertEqual(r["accepted"], 216)
        self.assertEqual({(tuple(x["fractions"]), x["source_resistance_ohm"], x["load_ohm"], tuple(x["inputs"])) for x in r["rows"]},
                         set(itertools.product(FRACTIONS, SOURCE_R, LOADS, INPUTS)))
        for row in r["rows"]:
            target = reference(row["fractions"], row["source_resistance_ohm"],
                               row["load_ohm"], row["inputs"])
            self.assertEqual(target, row["expected"])
            numeric = (max(abs(a-b) for a,b in zip(row["actual"][:-1], target[:-1])) <= V_LIMIT
                       and abs(row["actual"][-1]-target[-1]) <= I_LIMIT)
            self.assertEqual(numeric, row["numeric_pass"])
            self.assertEqual(row["within_10v_hypothetical_guard"], max(abs(v) for v in target[:-1]) < 10)
        refused = [row for row in r["rows"] if not row["numeric_pass"] or not row["within_10v_hypothetical_guard"]]
        self.assertEqual(len(refused), 8)
        self.assertTrue(all(row["inputs"] == [5.] * 10 for row in refused))
        self.assertEqual(set(r["mutant_output_errors_v"]), {"open_mx", "missing_donor5_feed", "second_feedback"})
        self.assertTrue(all(v > .4 for v in r["mutant_output_errors_v"].values()))
        self.assertFalse(r["actual_board_population_qualified"])
        self.assertFalse(r["physical_mx_and_knob_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_donor5_and_cross_board_cancellation(self):
        donor = reference((1.,) * 10, 0., 100000., (0.,) * 9 + (1.,))
        self.assertEqual(donor[9], 1.)
        self.assertEqual(donor[-3], -1.)
        self.assertAlmostEqual(donor[-1], 1e-5)
        opposite = reference((1.,) * 10, 0., 100000., (1.,) + (0.,) * 8 + (-1.,))
        self.assertEqual(opposite[-3], 0.)
        self.assertEqual(opposite[-2], 0.)
        self.assertAlmostEqual(opposite[-1], -1e-5)
