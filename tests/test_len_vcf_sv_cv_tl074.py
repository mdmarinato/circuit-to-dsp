"""Original translated CV control results, including all observed refusals."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf_sv_cv_tl074 import ROOT,TL074_SHA,PROBES

class LenVCFSVCVTL074Tests(TestCase):
    def test_actual_control_chain_observations(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf-sv-cv-tl074-475.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"ab4a1907160313b93d0c35761f56d96a6d438a37448da1bf4f6f10fd02d98941")
        d=json.loads(raw)
        self.assertEqual(d["model_sha256"],TL074_SHA)
        self.assertEqual(d["probes"],list(PROBES))
        self.assertEqual(d["observations"],300)
        self.assertEqual(len(d["rows"]),60)
        self.assertEqual(sum(v["pass"] for v in d["rows"]),29)
        self.assertEqual(sum(v["ideal_requires_output_beyond_rail"] for v in d["rows"]),28)
        self.assertTrue(all(not v["pass"] for v in d["rows"] if v["ideal_requires_output_beyond_rail"]))
        self.assertEqual(sum(not v["pass"] and not v["ideal_requires_output_beyond_rail"] for v in d["rows"]),3)
        self.assertFalse(d["frequency_port_chip_loading_included"])
        self.assertFalse(d["CEM3320_control_law_qualified"])
        self.assertFalse(d["thermal_tracking_qualified"])
        self.assertFalse(d["whole_circuit_DSP_qualified"])
