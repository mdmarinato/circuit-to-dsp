"""Original source identities and retained schematic/BOM differences."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc107_intake import ROOT,HASHES,pinned
class BMC107IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc107-intake-989.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"ffcc5562e88d59405cf18bc8b60c0eead2a344edbc24319ed7cd10e053dcbe9b")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual((r["schematic_dual_label"],r["BOM_dual_label"]),("TL062P","TL022"))
        self.assertEqual(r["logic_outputs"],["BOTH","1ONLY","2ONLY","NONE"])
        self.assertTrue(r["actual_dual_device_unknown"])
        self.assertEqual([q["http"]for q in r["author_pdf"].values()],[422]*3)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc107-dual-comparator")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]if "bartonmusicalcircuits.com"in a["url"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc107-dual-comparator"',1)[1].split("</details>",1)[0]
        self.assertIn("TL062P",card);self.assertIn("TL022",card);self.assertIn("HTTP 422",card)
        self.assertNotIn('class="scoped-reference"',card)
        for phrase in ("175 visible","0.6667 V","12 refusals","8 further","49,152 scalar","30/30"):
            self.assertIn(phrase,card)
        for cp in range(989,998):
            self.assertTrue(any(s.endswith(f"-{cp}.json")for s in r["repo_evidence"]))
        for phrase in ("four asymmetric simultaneous","8 inside overlap","11 visible pad roles"):
            self.assertIn(phrase,card)
        for cp in range(999,1002):
            self.assertTrue(any(s.endswith(f"-{cp}.json")for s in r["repo_evidence"]))
