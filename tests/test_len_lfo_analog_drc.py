"""Original LFO board DRC retains all observed warnings and errors."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_lfo_analog_drc import ROOT,HASHES


class LenLfoAnalogDrcTests(TestCase):
    def test_original_drc_is_not_waived(self):
        raw=(ROOT/"database/source-revision-audits/len-lfo-analog-drc-439.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "e807987b58a5da96a1076f91ff77e9f90df6556cc5f8e0cfe2d6ea584840c7eb")
        r=json.loads(raw);d=r["result"]
        self.assertEqual(d["source_sha256"],{n:v for n,v in HASHES.items() if n.endswith((".kicad_sch",".kicad_pcb",".kicad_pro"))})
        self.assertEqual(d["exit_code"],5)
        self.assertEqual(d["groups"]["violations"]["count"],126)
        self.assertEqual(d["groups"]["unconnected_items"]["count"],17)
        self.assertEqual(d["groups"]["schematic_parity"]["count"],0)
        self.assertEqual(len(d["unconnected_reported_same_net_labels"]),17)
        self.assertEqual(len(d["ignored_checks"]),6)
        self.assertFalse(d["copper_certified"])
        self.assertFalse(r["source_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
