"""Original historical two-channel Wavefolder v1 remains distinct from v2."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_len_wavefolder_v1_intake import ROOT,HASHES,GIT_HASHES,REVISION,pinned

class LenWavefolderV1IntakeTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-wavefolder-v1-intake-579.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"60e4ffe5c8835bcaf90a1ce182055df737b9428ecc90ee0426d955cde81d8030")
        r=json.loads(raw);self.assertEqual(r["source_revision"],REVISION);self.assertEqual(r["source_sha256"],HASHES);self.assertEqual(r["source_git_blob_sha1"],GIT_HASHES)
        q=r["review_XML"];self.assertEqual((q["components"],q["nets"],q["contacts"],q["declared_unit_contacts"]),(62,77,206,206))
        self.assertEqual(q["explicitly_excluded_refs"],["H1"])
        self.assertEqual(r["strict_schematic"]["status"],"observed");self.assertEqual(r["strict_board"]["reason"],"Anonymous electrical board pad.")
        self.assertEqual(len(r["anonymous_board_pads"]),4);self.assertTrue(r["historical_V1_distinct_from_V2"])
        self.assertTrue(r["author_external_placement_guide_only"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_wrong_source_refused(self):
        with TemporaryDirectory()as t:
            d=Path(t)
            with self.assertRaises(ValueError):pinned(d)
            (d/"README.md").write_text("not original")
            with self.assertRaises(ValueError):pinned(d)
