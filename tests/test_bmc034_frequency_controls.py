"""Separate revision finite ideal thresholds and necessary rail refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc034_frequency_controls import ROOT,REVISIONS,FRACTIONS,CVS,RAILS
class BMC034FrequencyTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc034-frequency-controls-961.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"227e666cccd8611737bf410d508e826c159dbbd701ed9ab4794b11f2b09d1666")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(80,80))
        self.assertEqual(len({(q["revision"],q["frequency_fraction_from_pin1"],q["FMOD_fraction_from_pin1"],q["forced_cv_v"],q["forced_filtered_rail_v"])for q in r["rows"]}),len(REVISIONS)*len(FRACTIONS)*len(CVS)*len(RAILS))
        self.assertEqual(r["threshold_outside_forced_rails_count"],4)
        self.assertFalse(r["actual_mechanical_taper_and_LF347_headroom_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
