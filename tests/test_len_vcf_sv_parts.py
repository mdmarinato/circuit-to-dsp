"""Pin manufacturer-authored documents; preserve exact model/thermal gaps."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf_sv_parts import ROOT,DOCS,MANUFACTURER_ROLES,CEM

class LenVCFSVPartsTests(TestCase):
    def test_primary_component_document_boundary(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf-sv-parts-470.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"980ac59914b676a468a7259994788965dc7b0eb93f36a065bcd8bcd4646adf76")
        d=json.loads(raw)
        self.assertEqual(d["documents"],{n:{"sha256":v[0],"url":v[1]} for n,v in DOCS.items()})
        self.assertEqual(len(d["manufacturer_diagram_pin_roles"]),18)
        for v in d["manufacturer_diagram_pin_roles"]:
            self.assertEqual(v["manufacturer_role"],MANUFACTURER_ROLES[v["pin"]])
            self.assertEqual(v["source_net"],CEM[v["pin"]])
        self.assertEqual(d["RT1_family_TCR_ppm_per_C"],3300)
        self.assertFalse(d["RT1_exact_F_tolerance_suffix_verified"])
        self.assertFalse(d["exact_CEM3320_spice_model_obtained"])
        self.assertFalse(d["actual_thermal_coupling_verified"])
        self.assertFalse(d["whole_circuit_DSP_qualified"])
