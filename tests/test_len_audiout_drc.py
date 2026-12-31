import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_audiout_intake import HASHES
ROOT=Path(__file__).resolve().parents[1]


class AudioutDRCTests(TestCase):
    def test_original_drc_refusal_stays_separate_from_contact_coverage(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-audiout-drc-282.json").read_text())
        q=r["result"]
        self.assertEqual(q["exit_code"],5)
        self.assertEqual(q["source_sha256"],{n:h for n,h in HASHES.items() if n.endswith((".kicad_sch",".kicad_pcb",".kicad_pro"))})
        self.assertEqual({k:v["count"] for k,v in q["groups"].items()},
                         {"violations":82,"unconnected_items":18,"schematic_parity":105})
        self.assertEqual(q["groups"]["unconnected_items"]["types"],[{"type":"unconnected_items","severity":"error","count":18}])
        self.assertIn("OUT-LINE-LEFT-NEG",q["unconnected_reported_same_net_labels"])
        self.assertIn("OUT-PHONES-RIGHT",q["unconnected_reported_same_net_labels"])
        self.assertFalse(q["copper_certified"])
        self.assertFalse(r["source_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
