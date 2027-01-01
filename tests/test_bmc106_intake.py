"""Pin source and preserve untested modifications and actual oscillation boundary."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc106_intake import ROOT,HASHES,pinned
class BMC106IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc106-intake-979.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"b777b41f13a6807dd470aedbd4b7b6a8c8f88e55f6ed0213cccef8274c5abe79")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["channels"],2)
        self.assertEqual(r["pole_series_min_ohm"],1000)
        self.assertEqual(r["resonance_ground_series_ohm"],33000)
        self.assertTrue(r["author_modifications_explicitly_untested"])
        self.assertEqual(r["author_pdf"]["/circuit-graph"]["http"],422)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertFalse(r["actual_max_resonance_saturation_and_oscillation_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc106-resonant-glide")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]if "bartonmusicalcircuits.com"in a["url"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc106-resonant-glide"',1)[1].split("</details>",1)[0]
        self.assertIn("A500K",card);self.assertIn("untested",card);self.assertIn("HTTP 422",card)
        self.assertNotIn('class="scoped-reference"',card)
        for phrase in ("125 visible", "230,400 scalar", "94 stable", "5 marginal", "26 unstable", "28/28", "108/108"):
            self.assertIn(phrase,card)
        for cp in range(979,988):
            self.assertTrue(any(s.endswith(f"-{cp}.json")for s in r["repo_evidence"]))
