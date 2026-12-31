"""Pinned actual passive CV observations with virtual summing ports."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf_sv_cv_passive import ROOT,FRACTIONS,NORMALS,STIMULI,TRIMS,PROBES

class LenVCFSVCVPassiveTests(TestCase):
    def test_actual_passive_panel_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf-sv-cv-passive-474.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"1074f43e35a9383a8564a1d80c1d4612c82d10f7603082e0f976eca3521d3e5c")
        d=json.loads(raw)
        self.assertEqual(len(d["rows"]),len(FRACTIONS)*len(NORMALS)*len(STIMULI)*len(TRIMS))
        self.assertEqual(d["observations"],480)
        self.assertEqual(d["probes"],list(PROBES))
        self.assertTrue(all(v["pass"] for v in d["rows"]))
        self.assertTrue(d["negative_control"]["refused"])
        self.assertFalse(d["actual_contacts_qualified"])
        self.assertFalse(d["actual_pot_curve_qualified"])
        self.assertFalse(d["CEM3320_control_law_qualified"])
        self.assertFalse(d["whole_circuit_DSP_qualified"])
