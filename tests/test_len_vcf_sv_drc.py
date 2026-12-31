"""Exact original board DRC warnings and failures remain visible."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf_sv_drc import ROOT,REVISION

class LenVCFSVDRCTests(TestCase):
    def test_original_drc_result(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf-sv-drc-467.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"b60ea22c864ea5a75af8465c8b2f1ff1f5a258ce1729a62bf14e1d84796860c7")
        d=json.loads(raw);r=d["result"]
        self.assertEqual(d["source_revision"],REVISION)
        self.assertEqual(r["exit_code"],5)
        self.assertEqual([r["groups"][k]["count"] for k in ("violations","unconnected_items","schematic_parity")],[88,15,132])
        self.assertEqual(len(r["ignored_checks"]),6)
        self.assertFalse(r["copper_certified"])
        self.assertFalse(d["source_certified"])
        self.assertFalse(d["whole_circuit_DSP_qualified"])
