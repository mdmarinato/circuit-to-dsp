"""Recheck all eight ladder node values and preserve hypothetical resistance scope."""
import gzip
import json
from hashlib import sha256
from unittest import TestCase

from scripts.check_bmc080_linearized_ladder import ROOT,PRIOR,RESISTANCE_PAIRS,DRIVES,LOADS,FREQS,reference


class BMC080LinearizedLadderTests(TestCase):
    def test_full_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc080-linearized-ladder-764.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"d0febcfe70606b1f02d7e40843527446ea798f133d78a783cdf40617b81bef8b")
        s=json.loads(raw)
        packed=(ROOT/s["full_receipt_path"]).read_bytes()
        self.assertEqual(sha256(packed).hexdigest(),s["full_receipt_gzip_sha256"])
        full=gzip.decompress(packed)
        self.assertEqual(sha256(full).hexdigest(),s["full_receipt_uncompressed_sha256"])
        r=json.loads(full)
        self.assertEqual(r["visible_source_review_sha256"],PRIOR)
        self.assertEqual(len(r["rows"]),len(RESISTANCE_PAIRS)*len(DRIVES)*len(LOADS)*len(FREQS))
        self.assertEqual((r["passes"],s["row_count"]),(320,320))
        for row in r["rows"]:
            expected=reference(row["imposed_diode_incremental_resistance_ohm"],row["forced_collector_drive"],row["hypothetical_top_load_ohm"],row["frequency_hz"])
            self.assertLessEqual(max(abs(complex(*a)-b)for a,b in zip(row["actual"],expected)),r["limit"])
            self.assertEqual(len(row["actual"]),8)
        self.assertGreater(r["omitted_fourth_cap_mutant_error"],.3)
        self.assertFalse(r["actual_diode_bias_current_and_resistance_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
