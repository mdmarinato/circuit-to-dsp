"""Actual extracted core host traces, no AVR execution or hardware equivalence."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_envelope2_host_core import ROOT,HASHES,SKETCH,TABLES,SCENARIOS


class LenEnvelope2HostCoreTests(TestCase):
    def test_exact_host_execution_population_and_scope(self):
        raw=(ROOT/"database/source-revision-audits/len-envelope2-host-core-455.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "6cce66ef4e4f604395998f26b3d72fa5e79d406344e15a43708647051f5fe241")
        r=json.loads(raw)
        self.assertEqual([v["scenario"] for v in r["rows"]],list(SCENARIOS))
        self.assertEqual(sum(v["frames"] for v in r["rows"]),52900)
        for row in r["rows"]:
            b=row["bound_execution"]
            self.assertEqual(b["sketch_sha256"],HASHES[SKETCH])
            self.assertEqual(b["table_header_sha256"],HASHES[TABLES])
            self.assertEqual(b["events_sha256"],sha256(SCENARIOS[row["scenario"]].encode()).hexdigest())
            self.assertTrue(b["repeat_exact"])
            self.assertEqual(row["last"],[0,0])
            self.assertEqual(row["out_of_nominal_12bit_samples"],0)
        self.assertEqual(r["rows"][0]["maximum"],[4095,0])
        self.assertEqual(r["rows"][1]["maximum"],[0,4095])
        self.assertFalse(r["AVR_integer_promotion_equivalence_verified"])
        self.assertFalse(r["AVR_firmware_compiled"])
        self.assertFalse(r["hardware_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
