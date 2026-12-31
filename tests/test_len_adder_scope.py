import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_adder_scope import GROUPS,LED_SHA

ROOT=Path(__file__).resolve().parents[1]

class AdderScopeTests(TestCase):
    def test_actual_whole_declared_ledger_is_not_full_behavior(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-scope-207.json").read_text())
        self.assertTrue(r["complete_declared_component_ledger"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual({v["control"] for v in r["negative_controls"] if v["refused"]},{"indicator_feedback","connector_mating","power_header"})
        self.assertEqual(r["component_groups"],{k:len(v) for k,v in GROUPS.items()})
        ledger={x["ref"]:x for x in r["ledger"]}
        self.assertEqual(len(ledger),52)
        self.assertEqual(sum(len(x["contacts"]) for x in ledger.values()),176)
        self.assertEqual(len({n for x in ledger.values() for n in x["contacts"].values()}),31)
        self.assertEqual([x for x,v in ledger.items() if not v["contacts"]],["A1"])
        self.assertEqual(ledger["J10"]["contacts"],ledger["J11"]["contacts"])
        self.assertEqual(len(ledger["J10"]["contacts"]),13)
        for d,ra,op_in,op_out in (("D1","R21","2","1"),("D2","R22","6","7")):
            self.assertEqual(ledger[d]["contacts"]["1"],ledger[ra]["contacts"]["1"])
            self.assertEqual(ledger[d]["contacts"]["1"],ledger["U3"]["contacts"][op_in])
            self.assertEqual(ledger[d]["contacts"]["2"],ledger["U3"]["contacts"][op_out])
        self.assertEqual(r["led_datasheet"]["sha256"],LED_SHA)
        self.assertFalse(r["led_datasheet"]["LED_behavior_qualified"])
        self.assertFalse(r["led_datasheet"]["manufacturer_SPICE_model_available_in_reviewed_document"])
