"""Original source allpass and archived fused behavior have distinct precision boundaries."""
import gzip,json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_room_source_allpass import ROOT,reference
class SuperRoomSourceAllpassTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-room-source-allpass-822.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"94dcf1750559af0f86f0ae226b31c2fac5ac20d80ccbdd990e28ee38a9e18d7c")
        s=json.loads(raw);packed=(ROOT/s["full_receipt_path"]).read_bytes()
        self.assertEqual(sha256(packed).hexdigest(),s["full_receipt_gzip_sha256"])
        data=gzip.decompress(packed)
        self.assertEqual(sha256(data).hexdigest(),s["full_receipt_uncompressed_sha256"])
        r=json.loads(data)
        self.assertEqual((r["cases"],r["source_reference_matches"],r["source_ELF_matches"]),(423,423,417))
        self.assertEqual(r["source_ELF_write_or_store_differences"],0)
        self.assertEqual(r["source_ELF_max_output_difference"],0.0001220703125)
        for row in r["rows"]:
            self.assertEqual(tuple(row["source_expected"]),reference(*row["case"]))
            self.assertTrue(row["source_matches_reference"])
        self.assertTrue(r["negative_fraction_source_cast_not_executed"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
