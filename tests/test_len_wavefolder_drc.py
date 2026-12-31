import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_wavefolder_intake import HASHES,REVISION
ROOT=Path(__file__).resolve().parents[1]
class WavefolderDrcTests(TestCase):
    def test_actual_original_drc_refusals_preserved(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-wavefolder-drc-347.json").read_text());d=r["result"]
        self.assertEqual(r["source_revision"],REVISION);self.assertEqual(d["exit_code"],5)
        self.assertEqual(d["source_sha256"],{n:v for n,v in HASHES.items() if n!="README.md"})
        self.assertEqual({k:v["count"] for k,v in d["groups"].items()},{"violations":90,"unconnected_items":5,"schematic_parity":59})
        self.assertEqual(d["unconnected_reported_same_net_labels"],["GND","IN-ATTEN-1","IN-ATTEN-2","OUT-1","OUT-2"])
        self.assertEqual(r["original_board_comparison_refusal"],"Anonymous electrical board pad.")
        self.assertFalse(r["source_certified"]);self.assertFalse(d["copper_certified"]);self.assertEqual(r["physical_fidelity"],"not_run")
