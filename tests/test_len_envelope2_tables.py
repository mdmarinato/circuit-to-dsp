"""Original desktop generator receipt, no AVR timing or physical qualification."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_envelope2_tables import ROOT,HASHES,GEN,HEADER,TABLES,NAMES,LENGTHS


class LenEnvelope2TablesTests(TestCase):
    def test_exact_original_tables_value_and_transport_identity(self):
        raw=(ROOT/"database/source-revision-audits/len-envelope2-tables-453.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "cb23a1c95ebf47adc2ffc1583989c6ca4985d30476c3f63d5d470f7343ce04d3")
        r=json.loads(raw)
        self.assertEqual(r["generator_source_sha256"],HASHES[GEN])
        self.assertEqual(r["generator_header_sha256"],HASHES[HEADER])
        self.assertEqual(r["original_table_header_sha256"],HASHES[TABLES])
        self.assertTrue(r["repeat_exact"])
        self.assertTrue(r["byte_identity_after_crlf_normalization"])
        self.assertEqual(r["actual_generated_sha256"],r["original_after_crlf_normalization_sha256"])
        self.assertEqual([v["name"] for v in r["rows"]],list(NAMES))
        self.assertEqual([v["values"] for v in r["rows"]],list(LENGTHS))
        self.assertEqual(sum(v["equal_values"] for v in r["rows"]),3330)
        self.assertFalse(r["AVR_firmware_compiled"])
        self.assertFalse(r["hardware_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
