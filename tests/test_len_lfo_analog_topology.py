"""Literal original two-channel LFO ledger; no waveform or physical claim."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_lfo_analog_topology import ROOT


class LenLfoAnalogTopologyTests(TestCase):
    def test_exact_complete_literal_population(self):
        raw=(ROOT/"database/source-revision-audits/len-lfo-analog-topology-441.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "e434aa3d04a16b425513baa3d28ac92a14f455b21e6acbf1f00cdcc7b4a4bedd")
        r=json.loads(raw)
        parts={v["ref"]:v for v in r["ledger"]}
        self.assertEqual(len(parts),80)
        self.assertEqual(sum(len(v["contacts"]) for v in parts.values()),234)
        self.assertEqual(r["mating_contact_pairs"],17)
        self.assertEqual(parts["J6"]["contacts"],parts["J7"]["contacts"])
        self.assertEqual(parts["SW1"]["contacts"],{"1":"RANGE-HI-1","2":"RANGE-1","3":"RANGE-LO-1"})
        self.assertEqual(parts["Q1"]["manufacturer_part"],"2N3904 PBFREE")
        self.assertEqual(parts["U1"]["manufacturer_part"],"TL074BCN")
        self.assertEqual(parts["C1"]["value"],"10N")
        self.assertEqual(parts["C2"]["value"],"470N")
        self.assertEqual(parts["A1"]["contacts"],{})
        self.assertEqual(len(r["negative_controls"]),7)
        self.assertTrue(all(v["refused"] for v in r["negative_controls"]))
        self.assertFalse(r["oscillation_qualified"])
        self.assertFalse(r["source_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
