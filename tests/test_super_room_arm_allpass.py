"""Archived allpass exact fused arithmetic, including guarded no-write cases."""
import gzip,json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_room_arm_allpass import ROOT,reference
class SuperRoomARMAllpassTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-room-arm-allpass-821.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"9f38742af817d46eb0f55953dddf8f060b8be6a57f44e43ae30715a26ec99879")
        summary=json.loads(raw);p=(ROOT/summary["full_receipt_path"]).read_bytes()
        self.assertEqual(sha256(p).hexdigest(),summary["full_receipt_gzip_sha256"])
        full=gzip.decompress(p)
        self.assertEqual(sha256(full).hexdigest(),summary["full_receipt_uncompressed_sha256"])
        d=json.loads(full)
        self.assertEqual((d["cases"],d["exact_matches"],d["guard_refusals"]),(424,424,4))
        for row in d["rows"]:
            want=reference(row["write_before"],row["delay_ms"],row["input"],row["modulation"])
            self.assertEqual(row["expected"],want)
            self.assertTrue(row["exact"])
        self.assertFalse(d["whole_ELF_main_or_peripherals_executed"])
        self.assertFalse(d["whole_circuit_DSP_qualified"])
