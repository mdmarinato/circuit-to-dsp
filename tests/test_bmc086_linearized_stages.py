"""Retain supported graph conditions and all earlier refused bias conditions."""
import gzip
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc086_linearized_stages import ROOT,PRIOR,LOADS,FREQS,reference


class BMC086LinearizedStagesTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc086-linearized-stages-776.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"a98adf7bffc5e09a8fcce56447358d67af2ee165033085b6db872ade13cc9315")
        s=json.loads(raw);packed=(ROOT/s["full_receipt_path"]).read_bytes()
        self.assertEqual(sha256(packed).hexdigest(),s["full_receipt_gzip_sha256"])
        full=gzip.decompress(packed);self.assertEqual(sha256(full).hexdigest(),s["full_receipt_uncompressed_sha256"])
        r=json.loads(full)
        self.assertEqual(r["prior_graph_receipt_sha256"],PRIOR)
        self.assertEqual((r["prior_supported_conditions"],r["prior_refused_conditions_retained"]),(22,50))
        self.assertEqual(len(r["rows"]),22*len(LOADS)*len(FREQS))
        self.assertEqual((r["passes"],s["row_count"]),(352,352))
        for row in r["rows"]:
            expected=reference(row["imposed_incremental_resistance_ohm"],row["hypothetical_output_load_ohm"],row["frequency_hz"])
            self.assertEqual(len(row["actual"]),10)
            self.assertLessEqual(max(abs(complex(*a)-b)for a,b in zip(row["actual"],expected)),r["limit"])
        self.assertGreater(r["wrong_fourth_cap_mutant_error"],.35)
        self.assertFalse(r["actual_fitted_diode_incremental_resistance_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
