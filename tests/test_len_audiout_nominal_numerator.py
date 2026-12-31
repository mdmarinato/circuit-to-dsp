import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_audiout_nominal_numerator import candidate
from scripts.check_len_audiout_coherent_fit import candidates
ROOT=Path(__file__).resolve().parents[1]


class AudioutNominalNumeratorTests(TestCase):
    def test_frozen_denominators_and_independent_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-audiout-nominal-numerator-295.json").read_text())
        f=candidates()
        self.assertEqual(len(r["results"]),256)
        self.assertFalse(set(r["training_hz"])&set(r["independent_hz"]))
        self.assertFalse(set(r["holdout_hz"])&set(r["independent_hz"]))
        for row in r["results"]:
            key=(tuple(row["pot_resistance_fractions"]),row["driver"],row["rail_v"],tuple(row["load_fixture_ohm"]),row["side"],row["port"])
            self.assertEqual(row["fit"]["denominator"],f[key]["denominator"])
            self.assertFalse(row["fit"]["denominator_changed"])
            self.assertFalse(row["independent"]["pass"])
        self.assertEqual(sum(v["holdout"]["pass"] for v in r["results"]),8)
        self.assertFalse(r["compiled_host_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_unstable_denominator_refused(self):
        with self.assertRaises(ValueError):
            candidate([100,200],[1+0j,1+0j],[1,-4,6,-4,1],384000,3)
