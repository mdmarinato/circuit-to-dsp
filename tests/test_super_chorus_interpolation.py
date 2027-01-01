"""Retain original source boundary mismatches alongside hypothetical result."""
import gzip,json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_chorus_interpolation import ROOT,LENGTH,positions,oracle

class SuperChorusInterpolationTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-chorus-interpolation-804.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"96cba8ffc4cbcf7315c3a55342b35327690525b48bd183e02e3aeca20fb3e8e9")
        s=json.loads(raw);packed=(ROOT/s["full_receipt_path"]).read_bytes()
        self.assertEqual(sha256(packed).hexdigest(),s["full_receipt_gzip_sha256"])
        data=gzip.decompress(packed)
        self.assertEqual(sha256(data).hexdigest(),s["full_receipt_uncompressed_sha256"])
        r=json.loads(data)
        self.assertEqual((len(r["rows"]),r["source_matches"],r["source_refusals"],r["hypothetical_matches"]),(2080,2070,10,2080))
        self.assertEqual([x["position"]for x in r["rows"]],positions())
        for row in r["rows"]:
            self.assertEqual(oracle(row["position"]),row["cyclic_expected"])
            self.assertEqual(abs(row["source_actual"]-row["cyclic_expected"]),row["source_error"])
            self.assertEqual(row["hypothetical_error"],0)
            if row["source_error"]:self.assertGreater(row["position"]%LENGTH,LENGTH-1)
        self.assertEqual(r["source_worst_sample_count_error"],1404.375)
        self.assertTrue(r["hypothetical_condition_not_original_firmware"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
