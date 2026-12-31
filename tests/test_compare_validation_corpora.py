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

    def enhanced_corpus(self,profile,*,enhanced):
        total,published=(51,12) if profile=="mna-cli" else (28,13)
        rows=[]
        for i in range(total):
            status="published" if i<published else "refused"
            key="profile" if profile=="mna-cli" else "form"
            row={"name":f"case{i}",key:"rc" if profile=="mna-cli" else "direct",
                 "expected":status,"actual":status,"passed":True}
            if profile=="two-word-cli" or enhanced:
                row["input_sha256"]=f"{i:064x}"
            if status=="published":
                if profile=="mna-cli":
                    row["probes"]=4
                if enhanced:
                    row.update(candidate_source_sha256=f"{i+1:064x}",receipt_integrity="verified")
            rows.append(row)
        result={"scope":"test","status":"passed","population":total,
                "published":published,"refused":total-published,"cases":rows}
        if enhanced:
            result["identity_schema"]="input-source-v2"
        if profile=="two-word-cli":
            result["excluded"]=19
        return result

    def test_mna_profile_requires_actual_probe_count(self):
        a=self.enhanced_corpus("mna-cli",enhanced=False)
        self.assertEqual(compare(a,a,profile="mna-cli")["input_hashes_compared"],0)
        b=deepcopy(a);b["cases"][0]["probes"]=3
        with self.assertRaises(ValueError):
            compare(a,b,profile="mna-cli")

    def test_enhanced_provenance_is_complete_and_compared(self):
        for profile,total,published in (("mna-cli",51,12),("two-word-cli",28,13)):
            a=self.enhanced_corpus(profile,enhanced=True)
            result=compare(a,a,profile=profile)
            self.assertEqual(result["input_hashes_compared"],total)
            self.assertEqual(result["recorded_source_hashes_compared"],published)
            self.assertFalse(result["legacy_schema_comparison"])
            for mutate in (
                lambda r:r["cases"][0].pop("input_sha256"),
                lambda r:r["cases"][0].update(candidate_source_sha256="bad"),
                lambda r:r["cases"][0].pop("receipt_integrity"),
                lambda r:r["cases"][-1].update(candidate_source_sha256="f"*64),
                lambda r:r.update(identity_schema="unknown"),
                lambda r:r.pop("population"),
            ):
                b=deepcopy(a);mutate(b)
                with self.subTest(profile=profile),self.assertRaises(ValueError):
                    compare(b,b,profile=profile)
            for field in ("input_sha256","candidate_source_sha256"):
                b=deepcopy(a);b["cases"][0][field]="f"*64
                with self.assertRaises(ValueError):
                    compare(a,b,profile=profile)

    def test_legacy_comparison_is_explicit_and_reports_missing_coverage(self):
        for profile,expected_inputs in (("mna-cli",0),("two-word-cli",28)):
            old=self.enhanced_corpus(profile,enhanced=False)
            new=self.enhanced_corpus(profile,enhanced=True)
            with self.assertRaisesRegex(ValueError,"Different identity schemas"):
                compare(old,new,profile=profile)
            for a,b in ((old,new),(new,old)):
                result=compare(a,b,profile=profile,allow_legacy_upgrade=True)
                self.assertTrue(result["legacy_schema_comparison"])
                self.assertEqual(result["input_hashes_compared"],expected_inputs)
                self.assertEqual(result["recorded_source_hashes_compared"],0)
            changed=deepcopy(new)
            changed["cases"][0]["name"]="changed"
            with self.assertRaises(ValueError):
                compare(old,changed,profile=profile,allow_legacy_upgrade=True)

    def test_revised_outcome_counts_cannot_claim_frozen_population(self):
        for profile in ("mna-cli","two-word-cli"):
            a=self.enhanced_corpus(profile,enhanced=False)
            row=a["cases"][0]
            row.update(expected="refused",actual="refused")
            a["published"]-=1;a["refused"]+=1
            with self.assertRaisesRegex(ValueError,"Frozen corpus outcome counts differ"):
                compare(a,a,profile=profile)
