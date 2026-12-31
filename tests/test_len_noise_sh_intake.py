"""Exact legacy inventory, empty-export refusal, and item-specific license."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_len_noise_sh_intake import ROOT,HASHES,GIT_HASHES,REVISION,pinned


class LenNoiseSHIntakeTests(TestCase):
    def test_original_legacy_intake_and_empty_export(self):
        raw=(ROOT/"database/source-revision-audits/len-noise-sh-intake-533.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"05182a6714962f9552292d4d274946608c55a45bd4e8d0ee7cf36888d88d4e2a")
        r=json.loads(raw);i=r["literal_legacy_inventory"]
        self.assertEqual(r["source_revision"],REVISION)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["source_git_blob_sha1"],GIT_HASHES)
        self.assertEqual((i["literal_component_unit_blocks"],i["power_symbol_blocks"],i["unique_non_power_refs"],i["local_symbol_definitions"]),(123,45,71,29))
        self.assertEqual(i["external_power_symbol_references"],{"power:+12VA":4,"power:-12VA":2})
        self.assertTrue(i["literal_inventory_not_connectivity"])
        for mode in ("original_CAD","exact_local_library_alias_diagnostic"):
            v=r[mode];self.assertEqual((v["exit_code"],v["sheets"],v["components"],v["net_count"],v["contact_count"]),(0,3,0,0,0))
            self.assertEqual(v["qualification"],"refused")
        self.assertEqual(r["source_license"],"CC BY-SA 4.0")
        self.assertTrue(r["author_PCB_is_placement_guide_only"])
        self.assertFalse(r["source_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_missing_or_wrong_exact_legacy_asset_refused(self):
        with TemporaryDirectory() as t:
            p=Path(t)
            with self.assertRaises(ValueError):pinned(p)
            (p/"README.md").write_text("not original")
            with self.assertRaises(ValueError):pinned(p)
