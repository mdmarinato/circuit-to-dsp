"""Original board code/name integrity does not waive physical pad blockers."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf_sv_board_codes import ROOT,HASHES

class LenVCFSVBoardCodesTests(TestCase):
    def test_exact_original_code_integrity(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf-sv-board-codes-479.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"c7ff3051c9b8b74f5b5ffd19c4f2797906673ec669678b00437be8dda85ab0e0")
        d=json.loads(raw)
        self.assertEqual(d["board_sha256"],HASHES["VCF-SV.kicad_pcb"])
        self.assertEqual(d["declared_net_count_including_zero"],58)
        self.assertEqual(len(d["numbered_assignments"]),236)
        self.assertEqual(d["footprint_count"],78)
        self.assertEqual(d["anonymous_counts"],{"np_thru_hole":4,"thru_hole":10})
        self.assertEqual(d["unassigned_numbered_pads"],[])
        self.assertEqual(d["declared_nonzero_without_numbered_pad"],[])
        self.assertEqual(len(d["negative_controls"]),4)
        self.assertTrue(all(v["refused"] for v in d["negative_controls"]))
        self.assertTrue(d["anonymous_electrical_pad_refusal_retained"])
        self.assertFalse(d["copper_certified"])
        self.assertFalse(d["whole_circuit_DSP_qualified"])
