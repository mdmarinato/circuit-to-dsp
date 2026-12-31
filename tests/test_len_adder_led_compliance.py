import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_adder_led_compliance import audit_source,interpolate

ROOT=Path(__file__).resolve().parents[1]
AUDITS=ROOT/"database/source-revision-audits"

class AdderLEDComplianceTests(TestCase):
    def test_reference_pin_or_rail_mutations_refuse(self):
        ledger=json.loads((AUDITS/"len-adder-scope-207.json").read_text())["ledger"]
        curves=json.loads((AUDITS/"len-adder-led-curve-220.json").read_text())["curves"]
        self.assertEqual(audit_source(ledger,curves),1000)
        d=next(v for v in ledger if v["ref"]=="D1")
        d["contacts"]["2"]=d["contacts"]["1"]
        with self.assertRaises(ValueError):audit_source(ledger,curves)
        self.assertIsNone(interpolate(curves["green"]["sampled_points"],.5))
        self.assertIsNone(interpolate(curves["green"]["sampled_points"],25.))
    def test_ideal_ceiling_is_not_real_swing(self):
        r=json.loads((AUDITS/"len-adder-led-compliance-221.json").read_text())
        self.assertEqual(r["declared_source_rail_v"],12)
        self.assertEqual(r["cases"],34)
        from collections import Counter
        self.assertEqual(Counter(v["status"] for v in r["results"]),{
            "inside_ideal_rail_ceiling_not_real_swing":20,"outside_observed_forward_graph":10,
            "above_ideal_rail_ceiling":3,"graph_interval_crosses_ideal_rail":1})
        lookup={(v["ideal_signal_v"],v["rail_v"]):v for v in r["results"]}
        self.assertEqual(lookup[10.,12]["status"],"above_ideal_rail_ceiling")
        self.assertEqual(lookup[-10.,12]["status"],"graph_interval_crosses_ideal_rail")
        self.assertEqual(lookup[0.,12]["status"],"outside_observed_forward_graph")
        self.assertFalse(r["actual_LED_model_qualified"])
        self.assertFalse(r["real_opamp_swing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
