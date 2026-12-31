import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_wavefolder_bjt_evidence import PDFS,PAGES
ROOT=Path(__file__).resolve().parents[1]
class WavefolderBjtEvidenceTests(TestCase):
    def test_exact_manufacturers_pin_audit_and_model_refusal(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-wavefolder-bjt-evidence-350.json").read_text())
        self.assertEqual(r["pdf_sha256"],PDFS);self.assertEqual(r["manufacturer_page_sha256"],PAGES)
        self.assertEqual(len(r["board_numbered_transistor_contacts"]),8)
        for v in r["board_numbered_transistor_contacts"]:
            self.assertEqual([(p["pin"],p["shape"],p["local_xy_mm"]) for p in v["pads"]],
                             [("1","rect",[0,0]),("2","circle",[2.54,0]),("3","circle",[5.08,0])])
        self.assertTrue(r["source_npn_datasheet_manufacturer_conflict"])
        self.assertEqual(r["model_search"]["npn_returned_candidate"],"CP392V-2N3904 / CP392.LIB bare die")
        self.assertFalse(r["model_search"]["candidate_used"]);self.assertTrue(r["model_search"]["absence_of_model_not_proven"])
        self.assertFalse(r["actual_transistor_model_qualified"]);self.assertFalse(r["source_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
