"""Original SCANNER case remains review-only; no conversion from two PDF pages."""
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_super_scanner_intake import ROOT,HASHES,GIT_HASHES,REVISION,pinned

class SuperScannerIntakeTest(TestCase):
    def test_pinned_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-scanner-intake-592.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"3d148e7b08137a62e9f1e59bb66903d6cf28820394ed36c8d00a6835359c512c")
        r=json.loads(raw);self.assertEqual(r["source_revision"],REVISION)
        self.assertEqual(r["source_sha256"],HASHES);self.assertEqual(r["source_git_blob_sha1"],GIT_HASHES)
        self.assertEqual({v["http"]for v in r["native"].values()},{415})
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertEqual([p["vector_objects"]for p in r["author_pdf"]["/circuit-graph"]["pages"]],[1094,629])
        self.assertFalse(r["native_diptrace_pin_net_export_qualified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_wrong_source(self):
        with TemporaryDirectory()as tmp:
            with self.assertRaises(ValueError):pinned(Path(tmp))
    def test_catalog_source_exact_and_blocked(self):
        x=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        c=next(c for c in x["cases"]if c["id"]=="ss-scanner-r2")
        self.assertEqual(c["state"],"observed_blocked")
        self.assertEqual(len(c["assets"]),9)
        self.assertEqual({a["sha256"]for a in c["assets"]},set(HASHES.values()))
        self.assertNotIn('class="scoped-reference"',(ROOT/"web/source-catalog.html").read_text().split('id="case-ss-scanner-r2"',1)[1].split("</details>",1)[0])
        names=("super-scanner-manufacturing-593.json","super-scanner-visual-ledger-594.json","super-scanner-cv-dc-595.json","super-scanner-offsets-596.json","super-scanner-channel-597.json")
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-ss-scanner-r2"',1)[1].split("</details>",1)[0]
        for name in names:
            self.assertIn("database/source-revision-audits/"+name,c["repo_evidence"])
            self.assertIn(name,card)
            receipt=json.loads((ROOT/"database/source-revision-audits"/name).read_text())
            self.assertFalse(receipt["whole_circuit_DSP_qualified"])
            self.assertEqual(receipt["physical_fidelity"],"not_run")
        self.assertIn("R24",c["observed"])
        self.assertIn("24",c["observed"])
        self.assertIn("physical",c["next_gate"])
        further=("super-scanner-parts-599.json","super-scanner-pot-bounds-600.json","super-scanner-jack-601.json")
        for name in further:
            self.assertIn("database/source-revision-audits/"+name,c["repo_evidence"])
            self.assertIn(name,card)
            receipt=json.loads((ROOT/"database/source-revision-audits"/name).read_text())
            self.assertFalse(receipt["whole_circuit_DSP_qualified"])
            self.assertEqual(receipt["physical_fidelity"],"not_run")
        self.assertIn("2/3 versus source symbol 1/2",c["observed"])
        self.assertIn("five unanchored refusals",c["observed"])
