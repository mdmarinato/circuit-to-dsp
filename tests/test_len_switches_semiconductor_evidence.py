import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_switches_semiconductor_evidence import PDFS,PAGES,JFETS,PNPS
ROOT=Path(__file__).resolve().parents[1]
class SwitchesSemiconductorEvidenceTests(TestCase):
    def test_actual_numbered_pads_and_model_absence_not_claimed(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-switches-semiconductor-evidence-381.json").read_text())
        self.assertEqual(r["pdf_sha256"],PDFS);self.assertEqual(r["model_index_sha256"],PAGES)
        self.assertEqual(set(r["manufacturer_fields"]),JFETS|PNPS)
        for ref in JFETS:self.assertEqual(r["manufacturer_fields"][ref]["part"],"J109-D26Z")
        for ref in PNPS:self.assertEqual(r["manufacturer_fields"][ref]["part"],"2N3906TAR")
        self.assertEqual({v["ref"] for v in r["board_pads"]},JFETS|PNPS)
        self.assertEqual(sum(len(v["pads"]) for v in r["board_pads"]),36)
        self.assertEqual(r["datasheet_pin_review"]["J109-D26Z"]["pin_functions"],{"1":"D","2":"S","3":"G"})
        self.assertEqual(r["exact_model_downloads"],{"J109-D26Z":"not_obtained","2N3906TAR":"not_obtained"})
        self.assertTrue(r["absence_of_model_not_proven"])
        self.assertFalse(r["source_certified"]);self.assertFalse(r["actual_semiconductor_models_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
