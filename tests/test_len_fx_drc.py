"""Original DRC observations remain independent of declared pad bijection."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_fx_drc import ROOT,HASHES,REVISION

class LenFXDRCTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-fx-drc-551.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f19277999c9649c8da0751a35f697340f4fbd7c4dc6d2bf421b977dae0199b16")
        r=json.loads(raw);self.assertEqual(r["source_revision"],REVISION)
        d=r["result"];self.assertEqual(d["kicad_version"],"10.0.8");self.assertEqual(d["exit_code"],5)
        self.assertEqual({k:v["count"]for k,v in d["groups"].items()},{"violations":76,"unconnected_items":15,"schematic_parity":115})
        self.assertEqual(len(d["unconnected_reported_same_net_labels"]),15)
        self.assertEqual(d["source_sha256"],{k:v for k,v in HASHES.items()if k.endswith((".kicad_sch",".kicad_pcb",".kicad_pro"))})
        self.assertFalse(d["copper_certified"]);self.assertFalse(r["source_certified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
