"""Reference standard pin assignments must not be mistaken for PCB continuity."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc094_db25_reference import ROOT, PRIOR, TASCAM_SHA, PIN_TABLE, validate_pin_table, measure


class BMC094DB25ReferenceTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc094-db25-reference-716.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "adb71fb841d0b5c210805b64cb68a64296cc830846a963d79a2c187f2fffd986")
        r=json.loads(raw)
        self.assertEqual((r["prior_receipt_sha256"],r["tascam_sha256"]),(PRIOR,TASCAM_SHA))
        self.assertEqual(r["assigned_contact_count"],24)
        self.assertEqual(r["reference_drawing_unassigned_pin"],13)
        self.assertEqual(tuple((row["hot"],row["cold"],row["ground"]) for row in r["reference_channels"]),PIN_TABLE)
        self.assertFalse(r["author_DB25_native_mapping_obtained"])
        self.assertFalse(r["physical_PCB_connector_and_continuity_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):measure(temp)

    def test_mutated_reference_rejected(self):
        validate_pin_table(PIN_TABLE)
        for bad in ([(12,24,25),*PIN_TABLE[1:]], [*PIN_TABLE[:-1],(1,14,13)],
                    [*PIN_TABLE[:-1],PIN_TABLE[0]],PIN_TABLE[:-1]):
            with self.assertRaises(ValueError):validate_pin_table(bad)
