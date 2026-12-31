"""Historical original DRC conditions remain even for a matched pad inventory."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_wavefolder_v1_drc import ROOT,HASHES,REVISION

class LenWavefolderV1DRCTest(TestCase):
    def test_original_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-wavefolder-v1-drc-581.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"5ff14d0b51990298fefecc7d2418d347820c6ad7531581ca44055fb908b7d03b")
        r=json.loads(raw);self.assertEqual(r["source_revision"],REVISION);d=r["result"]
        self.assertEqual((d["kicad_version"],d["exit_code"]),("10.0.8",5))
        self.assertEqual({k:v["count"]for k,v in d["groups"].items()},{"violations":126,"unconnected_items":19,"schematic_parity":176})
        self.assertEqual(d["unconnected_reported_same_net_labels"].count("GND"),5)
        self.assertEqual(d["source_sha256"],{k:v for k,v in HASHES.items()if k.endswith((".kicad_sch",".kicad_pcb",".kicad_pro"))})
        self.assertFalse(d["copper_certified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
