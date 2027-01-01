"""Test scoped frame guards and actual independent Vult hosts."""
import json
from hashlib import sha256
from unittest import TestCase
from circuit2dsp.ideal_mx_mixer import PROFILE_ID, VULT_SOURCE, validate_frame
from scripts.check_ideal_mx_mixer import ROOT, PRIOR, measure


class IdealMXMixerTest(TestCase):
    def test_guards(self):
        valid = [0.] * 10 + [.5] * 10
        self.assertEqual(validate_frame(valid), tuple(valid))
        for invalid in (valid[:-1], [True]+valid[1:], [.11]+valid[1:],
                        [float("nan")]+valid[1:], valid[:-1]+[1.01]):
            with self.assertRaises(ValueError):
                validate_frame(invalid)

    def test_receipt_and_replay(self):
        raw = (ROOT / "database/source-revision-audits/ideal-mx-mixer-705.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "8bdf32b123855dc792bafc43658b588fc7adf40278ec6f718ba2c637712b62f2")
        r = json.loads(raw)
        self.assertEqual(r["profile_id"], PROFILE_ID)
        self.assertEqual(r["source_sha256"], sha256(VULT_SOURCE.encode()).hexdigest())
        self.assertEqual(r["prior_receipt_sha256"], PRIOR)
        self.assertEqual(r["scalar_comparisons_per_host"], 12804)
        self.assertTrue(r["pass"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        current = measure()
        self.assertTrue(current["pass"])
        self.assertEqual(current["source_sha256"], r["source_sha256"])
        self.assertTrue(current["basis_isolation_exact"])
        self.assertTrue(current["cross_board_center_silence_nulls_exact"])
        self.assertTrue(current["JS_repeat_partition_exact"])
        self.assertTrue(current["native_repeat_exact"])
        self.assertFalse(current["actual_expansion_hardware_qualified"])
