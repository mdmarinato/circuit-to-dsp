"""Original BMC021 source and specific board-warning evidence."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc021_intake import ROOT,HASHES,pinned

class BMC021IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc021-intake-839.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"b2a8073256182278950443684f661634e856afd7942cba9404097f529b5f394b")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["authored_repeated_channels"],2)
        self.assertEqual(r["visible_first_channel_opamp_pins"],[[2,3,1],[6,5,7],[9,10,8],[13,12,14]])
        self.assertEqual(r["board_erratum_page"],6)
        self.assertFalse(r["board_topology_erratum"]["installed_board_revision_and_continuity_verified"])
        self.assertEqual(r["author_pdf"]["/circuit-graph"]["http"],422)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertFalse(r["native_complete_numbered_graph_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc021-full-wave-dual-rectifier")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc021-full-wave-dual-rectifier"',1)[1].split("</details>",1)[0]
        self.assertIn("MOTM silkscreen",card)
        self.assertIn("HTTP 422",card)
        self.assertIn("54/54",card)
        self.assertIn("12 exact transition refusals",card)
        self.assertNotIn('class="scoped-reference"',card)
