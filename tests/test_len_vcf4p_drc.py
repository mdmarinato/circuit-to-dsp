"""Original VCF-4P DRC counts and explicit refusal."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf4p_drc import ROOT,REVISION


class LenVCF4PDRCTests(TestCase):
    def test_original_board_drc(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf4p-drc-520.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"adf2560cf7a1c123a8ed32e932a252439a659401921817e6df9f07fb283a12a9")
        d=json.loads(raw);r=d["result"]
        self.assertEqual(d["source_revision"],REVISION)
        self.assertEqual(r["exit_code"],5)
        self.assertEqual([r["groups"][k]["count"] for k in ("violations","unconnected_items","schematic_parity")],[72,8,133])
        self.assertIn({"type":"net_conflict","severity":"warning","count":70},r["groups"]["schematic_parity"]["types"])
        self.assertEqual(len(r["ignored_checks"]),6)
        self.assertFalse(r["copper_certified"])
        self.assertFalse(d["source_certified"])
        self.assertFalse(d["whole_circuit_DSP_qualified"])
