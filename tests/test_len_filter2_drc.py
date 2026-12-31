import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_filter2_intake import HASHES,REVISION
ROOT=Path(__file__).resolve().parents[1]
class Filter2DrcTests(TestCase):
    def test_original_board_drc_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-filter2-drc-354.json").read_text());d=r["result"]
        self.assertEqual(r["source_revision"],REVISION);self.assertEqual(d["exit_code"],5)
        self.assertEqual(d["source_sha256"],{n:v for n,v in HASHES.items() if n!="README.md"})
        self.assertEqual({k:v["count"] for k,v in d["groups"].items()},{"violations":96,"unconnected_items":18,"schematic_parity":72})
        self.assertEqual(len(d["unconnected_reported_same_net_labels"]),18)
        self.assertEqual(r["original_board_comparison_refusal"],"Missing or duplicate declared unit pins.")
        self.assertFalse(r["source_certified"]);self.assertFalse(d["copper_certified"]);self.assertEqual(r["physical_fidelity"],"not_run")
