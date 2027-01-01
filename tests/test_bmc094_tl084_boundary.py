"""Keep translated model distinct from original and preserve high-frequency refusals."""
import json
import gzip
from hashlib import sha256
from collections import Counter
from unittest import TestCase
from scripts.check_bmc094_tl084_boundary import ROOT, PRIOR, MODEL_SHA


class BMC094TL084BoundaryTest(TestCase):
    def test_receipt(self):
        raw = (ROOT / "database/source-revision-audits/bmc094-tl084-boundary-713.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "2be37af6ec9d97716add00165d1fa98ae9003369f2e757d3ad03f056d9eac25e")
        summary=json.loads(raw)
        packed=(ROOT/summary["full_receipt_path"]).read_bytes()
        self.assertEqual(sha256(packed).hexdigest(),summary["full_receipt_gzip_sha256"])
        full=gzip.decompress(packed)
        self.assertEqual(sha256(full).hexdigest(),summary["full_receipt_uncompressed_sha256"])
        r=json.loads(full)
        self.assertEqual(summary["row_count"],len(r["rows"]))
        self.assertEqual({k:v for k,v in r.items() if k!="rows"},
                         {k:v for k,v in summary.items() if k not in ("row_count","full_receipt_path","full_receipt_uncompressed_sha256","full_receipt_gzip_sha256")})
        self.assertEqual(r["native_refusal_receipt_sha256"], PRIOR)
        self.assertEqual(r["model_sha256"], MODEL_SHA)
        self.assertEqual((r["passes"],len(r["rows"]),r["null_passes"],r["null_cases"]),
                         (1248,1440,480,480))
        self.assertEqual(Counter((row["rail_v"],row["frequency_hz"]) for row in r["rows"] if not row["pass"]),
                         {(15.,40000):48,(15.,60000):48,(12.,40000):48,(12.,60000):48})
        for row in r["rows"]:
            self.assertEqual(row["pass"],all(c["pass"] for c in row["checks"]))
        self.assertTrue(r["12v_is_extrapolation_diagnostic"])
        self.assertFalse(r["actual_TL084_package_and_rails_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
