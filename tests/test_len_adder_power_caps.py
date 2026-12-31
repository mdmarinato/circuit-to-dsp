import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_adder_power_caps import audit,deck

ROOT=Path(__file__).resolve().parents[1]
AUDITS=ROOT/"database/source-revision-audits"

class AdderPowerCapsTests(TestCase):
    def test_polarity_and_package_supply_mutations_refuse(self):
        ledger=json.loads((AUDITS/"len-adder-scope-207.json").read_text())["ledger"]
        a=audit(ledger)
        self.assertAlmostEqual(a["positive_f"],10.4e-6)
        self.assertAlmostEqual(a["negative_f"],10.4e-6)
        c=next(x for x in ledger if x["ref"]=="C4")
        c["contacts"]["1"],c["contacts"]["2"]=c["contacts"]["2"],c["contacts"]["1"]
        with self.assertRaises(ValueError):audit(ledger)
        self.assertIn("C4 0 vn",deck(12,"positive"))
        self.assertNotIn("C5 ",deck(12,"positive","omit_C5"))
        with self.assertRaises(ValueError):deck(12,"positive","unknown")
    def test_actual_capacitor_only_admittance_receipt(self):
        r=json.loads((AUDITS/"len-adder-power-caps-223.json").read_text())
        self.assertEqual((r["cap_count"],r["package_count"],r["AC_vector_observations"]),(10,4,336))
        self.assertEqual(len(r["results"]),12)
        for v in r["results"]:
            self.assertEqual(v["matches_original_ideal_capacitance"],v["control"] is None or v["driver"]=="negative")
            self.assertAlmostEqual(v["max_other_rail_current_a"],0,places=12)
        self.assertFalse(r["real_supply_impedance_qualified"])
        self.assertFalse(r["capacitor_ESR_qualified"])
        self.assertFalse(r["package_coupling_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
