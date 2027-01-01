"""Preserve four outputs and actual taper ambiguity at source intake."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc041_intake import ROOT,HASHES,pinned


class BMC041IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc041-intake-785.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"69d0acc0769208e4796e9b518cc7f34d6f71b55829226167b7891228fedc66c8")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["visible_outputs"],["+1","+2","-1","-2"])
        self.assertEqual(r["visible_ic_packages"],{"TL074P":2,"TL072P":1})
        self.assertEqual(r["taper_discrepancy"],{"PCB_marked":"linear","BOM_and_schematic":"log","actual_fitted":None})
        self.assertEqual(r["author_pdf"]["/circuit-graph"]["http"],422)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertEqual(r["author_pdf"]["/schematic-review?page=3"]["status"],"needs_review")
        self.assertFalse(r["native_package_membership_and_jack_contacts_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)

    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc041-cv-spreader")
        self.assertEqual(r["state"],"observed_review")
        self.assertEqual({a["sha256"]for a in r["assets"]if a["format"]!="spice_model"},set(HASHES.values()))
        self.assertEqual(len([a for a in r["assets"]if a["format"]=="spice_model"]),2)
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc041-cv-spreader"',1)[1].split("</details>",1)[0]
        self.assertIn("PCB marked linear",card)
        self.assertIn("actual fitted taper unknown",card)
        self.assertNotIn('class="scoped-reference"',card)
        for token in ("22 necessary rail refusals","57/58 eligible pass","114.3 nV numeric refusal","bmc041-four-outputs-786.json","bmc041-precision-recheck-787.json","132 logical terminal incidences","262,144 scalars per host","124/128","100 refused","bmc041-candidate-ac-797.json.gz","ideal-spreader-holdout-794.json","bmc041-loaded-rail-dc-796.json"):
            self.assertIn(token,card)
