"""The actual CLI corpus producers retain input and verified output identity."""
from hashlib import sha256
import unittest

from scripts.check_mna_cli_bundle_corpus import evaluate, population
from scripts.check_mna_sallen_key import deck
from scripts.check_sallen_two_word_cli_corpus import POPULATION, evaluate as two_word
from scripts.verify_sallen_signed_receipt import check_hash


class CorpusProducerIdentityTests(unittest.TestCase):
    def assert_identity(self, row, raw):
        self.assertTrue(row["passed"], row)
        self.assertEqual(row["input_sha256"], sha256(raw).hexdigest())
        if row["actual"] == "published":
            self.assertTrue(check_hash(row["candidate_source_sha256"]))
            self.assertEqual(row["receipt_integrity"], "verified")
        else:
            self.assertNotIn("candidate_source_sha256", row)
            self.assertNotIn("receipt_integrity", row)

    def test_real_mna_profile_publication_and_refusal(self):
        cases = population()
        for profile in ("rc", "rlc", "rlc-kernel"):
            for selected in (True, False):
                item = next(r for r in cases if r[2] == profile and r[3] == selected)
                with self.subTest(profile=profile, selected=selected):
                    self.assert_identity(evaluate(*item), item[1])

    def test_real_two_word_forms_publication_and_refusal(self):
        for case, reverse in POPULATION:
            if case.name not in {"mid_high_q", "boundary_high_q_below"} or reverse:
                continue
            for form in ("direct", "signed"):
                with self.subTest(case=case.name, form=form):
                    self.assert_identity(two_word(case, reverse, form), deck(case, reverse=reverse))
