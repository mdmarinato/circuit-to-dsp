"""Four author PDF pages remain review-only and native export unavailable."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_super_svfs_intake import ROOT,HASHES,GIT_HASHES,REVISION,pinned

class SuperSVFsIntakeTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-svfs-intake-603.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"7090209f0370682247dee094123b98aefc30527811f3a650e4827b12020078ef")
        r=json.loads(raw);self.assertEqual(r["source_revision"],REVISION)
        self.assertEqual(r["source_sha256"],HASHES);self.assertEqual(r["source_git_blob_sha1"],GIT_HASHES)
        self.assertEqual({v["http"]for v in r["native"].values()},{415})
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertEqual([p["vector_objects"]for p in r["author_pdf"]["/circuit-graph"]["pages"]],[1366,978,481,481])
        self.assertFalse(r["native_diptrace_pin_net_export_qualified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_wrong_source(self):
        with TemporaryDirectory()as tmp:
            with self.assertRaises(ValueError):pinned(Path(tmp))
    def test_catalog_source_exact_and_blocked(self):
        x=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        c=next(c for c in x["cases"]if c["id"]=="ss-svfs-r3")
        self.assertEqual(c["state"],"observed_blocked")
        self.assertEqual(len(c["assets"]),9)
        self.assertEqual({a["sha256"]for a in c["assets"]},set(HASHES.values()))
        self.assertNotIn('class="scoped-reference"',(ROOT/"web/source-catalog.html").read_text().split('id="case-ss-svfs-r3"',1)[1].split("</details>",1)[0])
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-ss-svfs-r3"',1)[1].split("</details>",1)[0]
        for name in ("super-svfs-manufacturing-604.json","super-svfs-visual-boundary-605.json"):
            self.assertIn("database/source-revision-audits/"+name,c["repo_evidence"])
            self.assertIn(name,card)
            receipt=json.loads((ROOT/"database/source-revision-audits"/name).read_text())
            self.assertFalse(receipt["whole_circuit_DSP_qualified"])
            self.assertEqual(receipt["physical_fidelity"],"not_run")
        self.assertIn("docs/evidence/diptrace-schematic-xml-review.md",c["repo_evidence"])
        self.assertIn("U6",c["observed"])
        self.assertIn("V2164",c["observed"])
        self.assertIn("physical",c["next_gate"])
        further=("super-svfs-v2164-616.json","super-svfs-vca-input-617.json","super-svfs-integrator-bias-618.json",
                 "super-svfs-input-inverter-619.json","super-svfs-control-boundary-620.json","super-svfs-fixed-ideal-loop-621.json",
                 "super-svfs-fixed-translated-loop-622.json","super-svfs-fixed-loop-transient-623.json",
                 "super-svfs-panel-cv-624.json","super-svfs-panel-control-joint-625.json","super-svfs-negative-reference-626.json")
        for name in further:
            self.assertIn("database/source-revision-audits/"+name,c["repo_evidence"])
            self.assertIn(name,card)
            receipt=json.loads((ROOT/"database/source-revision-audits"/name).read_text())
            self.assertFalse(receipt["whole_circuit_DSP_qualified"])
            self.assertEqual(receipt["physical_fidelity"],"not_run")
        self.assertIn("192 AC refusals",c["observed"])
        self.assertIn("three unstable",c["observed"])
        self.assertIn("27 current-budget refusals",c["observed"])
