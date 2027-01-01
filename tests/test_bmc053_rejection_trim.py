"""Independent candidate differential voltages; no OTA physical transfer."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc053_rejection_trim import ROOT,REVISIONS,TRIMS,FRACTIONS,DRIVES,RAILS
class BMC053RejectionTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc053-rejection-trim-937.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"1e1410110f29debb766b45bf00617cdc5ffcc268f38fa8ef8bfd85d931d54ce5")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(180,180))
        self.assertEqual(len({(q["revision"],q["audio_fraction"],q["forced_buffer_v"],tuple(q["rejection_fractions"]),q["forced_rail_v"])for q in r["rows"]}),len(REVISIONS)*len(TRIMS)*len(FRACTIONS)*len(DRIVES)*len(RAILS))
        self.assertTrue(all(q["max_error_v"]<=r["limit_v"]for q in r["rows"]))
        self.assertFalse(r["actual_OTA_input_impedance_diode_and_rejection_calibration_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
