"""Original VCAs rev2 source native refusal and revision-label ambiguity."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_super_vcas_intake import ROOT,HASHES,GIT_HASHES,REVISION,pinned

class SuperVCAsIntakeTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-vcas-intake-628.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"adea8731bfb79bf89269a5c88a4ef329655e518164424fca30043cf7134a0c44")
        r=json.loads(raw);self.assertEqual(r["source_revision"],REVISION)
        self.assertEqual(r["source_sha256"],HASHES);self.assertEqual(r["source_git_blob_sha1"],GIT_HASHES)
        self.assertEqual({v["http"]for v in r["native"].values()},{415})
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertEqual([p["vector_objects"]for p in r["author_pdf"]["/circuit-graph"]["pages"]],[993,2135])
        self.assertTrue(r["placement_filename_revision_1_vs_BOM_revision_2"])
        self.assertFalse(r["native_diptrace_pin_net_export_qualified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_wrong_source(self):
        with TemporaryDirectory()as tmp:
            with self.assertRaises(ValueError):pinned(Path(tmp))
    def test_catalog_source_exact_and_blocked(self):
        x=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        c=next(c for c in x["cases"]if c["id"]=="ss-vcas-r2")
        self.assertEqual(c["state"],"observed_blocked")
        self.assertEqual(len(c["assets"]),9)
        self.assertEqual({a["sha256"]for a in c["assets"]},set(HASHES.values()))
        self.assertNotIn('class="scoped-reference"',(ROOT/"web/source-catalog.html").read_text().split('id="case-ss-vcas-r2"',1)[1].split("</details>",1)[0])
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-ss-vcas-r2"',1)[1].split("</details>",1)[0]
        further=("manufacturing-629","visual-630","reference-budget-631","mixer-routing-632",
                 "parts-633","slider-cv-634","attenuverter-635","attenuverter-ac-636")
        for name in further:
            path="database/source-revision-audits/super-vcas-"+name+".json"
            self.assertIn(path,c["repo_evidence"])
            self.assertIn(path,card)
            receipt=json.loads((ROOT/path).read_text())
            self.assertFalse(receipt["whole_circuit_DSP_qualified"])
            self.assertEqual(receipt["physical_fidelity"],"not_run")
        for evidence in ("157/157","R1 2 kΩ versus BOM 1 kΩ","six 60 kHz refusals","DNP","WQP"):
            self.assertIn(evidence,c["observed"])
            self.assertIn(evidence,card)
