"""Corpus comparison binds identities and classifications, not only totals."""
from copy import deepcopy
import unittest

from scripts.compare_validation_corpora import compare


class CorpusComparisonTests(unittest.TestCase):
    def corpus(self):
        rows=[]
        for i in range(28):
            status="published" if i<24 else "refused"
            row={"name":f"case{i}","input_sha256":f"{i:064x}",
                 "expected":status,"actual":status,"passed":True}
            if status=="published":
                row.update(candidate_source_sha256=f"{i+1:064x}",receipt_integrity="verified")
            rows.append(row)
        return {"scope":"test","status":"passed","population":28,"published":24,"refused":4,"cases":rows}

    def test_match_identity_even_if_rows_are_reordered(self):
        a=self.corpus();b=deepcopy(a);b["cases"].reverse()
        r=compare(a,b,profile="signed-cli")
        self.assertEqual(r["cases"],28)
        self.assertEqual(r["input_hashes_compared"],28)
        self.assertEqual(r["recorded_source_hashes_compared"],24)

    def test_reject_changed_id_hash_status_source_and_duplicate(self):
        a=self.corpus()
        mutations=[
            lambda r:r["cases"][0].update(name="other"),
            lambda r:r["cases"][0].update(input_sha256="f"*64),
            lambda r:r["cases"][0].update(candidate_source_sha256="f"*64),
            lambda r:r["cases"][0].update(actual="refused"),
            lambda r:r["cases"][0].update(passed=False),
            lambda r:r["cases"][1].update(name="case0"),
            lambda r:r.update(published=26),
        ]
        for mutate in mutations:
            b=deepcopy(a);mutate(b)
            with self.assertRaises(ValueError):
                compare(a,b,profile="signed-cli")

    def test_mna_profile_requires_actual_probe_count(self):
        rows=[{"name":f"case{i}","profile":"rc","expected":"published","actual":"published",
               "passed":True,"probes":4} for i in range(51)]
        a={"scope":"test","status":"passed","population":51,"published":51,"refused":0,"cases":rows}
        self.assertEqual(compare(a,a,profile="mna-cli")["input_hashes_compared"],0)
        b=deepcopy(a);b["cases"][0]["probes"]=3
        with self.assertRaises(ValueError):
            compare(a,b,profile="mna-cli")
