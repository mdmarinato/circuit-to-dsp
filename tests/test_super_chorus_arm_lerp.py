"""Archive CPU matches exact source host but both retain cyclic-wrap refusals."""
import json,gzip
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_chorus_arm_lerp import ROOT,positions
class SuperChorusARMLerpTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-chorus-arm-lerp-807.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"7bad3c70351655d1f959bdd47733a68d35b146586a16801723c0bfc696fdb591")
        r=json.loads(raw);packed=(ROOT/r["full_receipt_path"]).read_bytes()
        self.assertEqual(sha256(packed).hexdigest(),r["full_receipt_gzip_sha256"])
        raw=gzip.decompress(packed)
        self.assertEqual(sha256(raw).hexdigest(),r["full_receipt_uncompressed_sha256"])
        v=json.loads(raw)
        self.assertEqual((v["source_host_matches"],v["cyclic_matches"],v["cyclic_refusals"]),(2080,2070,10))
        self.assertEqual([x["position"]for x in v["rows"]],positions())
        for a in v["rows"]:
            self.assertEqual(a["ELF_output"],a["source_host_output"])
            self.assertEqual(abs(a["ELF_output"]-a["cyclic_expected"]),a["error"])
            self.assertLessEqual(a["instructions"],35)
        self.assertFalse(v["whole_ELF_main_executed"])
        self.assertFalse(v["physical_MCU_or_peripherals_executed"])
