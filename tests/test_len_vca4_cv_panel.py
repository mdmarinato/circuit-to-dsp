"""Exact original CV panel passive loading with independent normal control."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vca4_cv_panel import ROOT,MASKS,SETTINGS,SOURCES,PROBES

class LenVCA4CVPanelTests(TestCase):
    def test_exact_actual_passive_panel(self):
        raw=(ROOT/"database/source-revision-audits/len-vca4-cv-panel-488.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"db931f07332e49c9d38e7ad10de4644d737a5b19cc8ac95c0af2b2dcead2b688")
        d=json.loads(raw)
        self.assertEqual(len(d["rows"]),len(MASKS)*len(SETTINGS)*len(SOURCES))
        self.assertEqual(d["observations"],768)
        self.assertEqual(d["probes"],list(PROBES))
        self.assertTrue(all(v["pass"] for v in d["rows"]))
        self.assertTrue(d["negative_control"]["refused"])
        for key in ("actual_LM4040_qualified","actual_pot_curve_qualified","actual_jack_contacts_qualified","actual_SSI2164_gain_qualified","whole_circuit_DSP_qualified"):
            self.assertFalse(d[key])
