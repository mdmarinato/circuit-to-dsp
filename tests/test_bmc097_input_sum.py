"""Check all independent input branches, signed mixing and AC coupling."""
import itertools
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc097_input_sum import ROOT,PRIOR,DRIVES,SOURCES,FREQS,reference


class BMC097InputSumTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc097-input-sum-724.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"26577c2ec86f9894430294ab1d5415918adb0c9f7afadf9cd0969feccef96794")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual(r["passes"],120)
        self.assertEqual({(tuple(x["drive"]),tuple(x["source_resistance_ohm"]),x["frequency_hz"])for x in r["rows"]},
                         set(itertools.product(DRIVES,SOURCES,FREQS)))
        for row in r["rows"]:
            want=reference(row["drive"],row["source_resistance_ohm"],row["frequency_hz"])
            self.assertLessEqual(abs(complex(*row["actual_sum"])-want),r["limit"])
            self.assertLessEqual(abs(complex(*row["actual_virtual_ground"])),r["limit"])
        self.assertGreater(r["missing_AC_cap_error"],.9)
        self.assertFalse(r["actual_opamp_and_rectifier_loading_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
