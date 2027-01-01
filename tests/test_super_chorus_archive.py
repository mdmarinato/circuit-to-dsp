"""Both original ELF files match, older/separate BIN must remain a refusal."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_chorus_archive import ROOT,EXTRA,load_payload
class SuperChorusArchiveTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-chorus-archive-806.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"10b3e6d6594cb6a2a3421648d910c445841ed28d83abe5a8ebeddae75f4abad8")
        r=json.loads(raw)
        self.assertEqual(r["additional_exact_assets"],EXTRA)
        self.assertTrue(r["whole_ELF_equal"])
        self.assertFalse(r["BIN_payload_equal"])
        self.assertEqual((r["load_image_bytes"],r["archived_BIN_bytes"],r["overlapping_different_byte_positions"]),(32888,32660,26602))
        self.assertEqual(r["lerp_instructions_count"],39)
        self.assertTrue(r["fused_multiply_add_observed"])
        self.assertTrue(r["instruction_tamper_refused"])
        self.assertFalse(r["source_to_binary_reproducibility_qualified"])
        with self.assertRaises(ValueError):load_payload(b"ELF")
