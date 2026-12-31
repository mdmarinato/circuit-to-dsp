"""Exact original Envelope2 DRC preserves actual errors and parity findings."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_envelope2_drc import ROOT,HASHES


class LenEnvelope2DrcTests(TestCase):
    def test_original_drc_not_waived(self):
        raw=(ROOT/"database/source-revision-audits/len-envelope2-drc-451.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "78a5fd10f9c2989f5a839d18fc7d77ae54107daf8c9fdf56cd6ada48d8722e38")
        r=json.loads(raw);d=r["result"]
        self.assertEqual(d["source_sha256"],{n:v for n,v in HASHES.items() if n.endswith((".kicad_sch",".kicad_pcb",".kicad_pro"))})
        self.assertEqual(d["exit_code"],5)
        self.assertEqual(d["groups"]["violations"]["count"],84)
        self.assertEqual(sum(v["count"] for v in d["groups"]["violations"]["types"] if v["severity"]=="error"),5)
        self.assertEqual(d["groups"]["unconnected_items"]["count"],19)
        self.assertEqual(d["groups"]["schematic_parity"]["count"],88)
        self.assertEqual(len(d["ignored_checks"]),6)
        self.assertFalse(d["copper_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
