"""Completeness of the inventory does not imply complete circuit behavior."""
import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_buff_mult_scope import EXPECTED,role,audit,LED_SHA

ROOT=Path(__file__).resolve().parents[1]

class LenBuffMultScopeTest(TestCase):
    def test_reviewed_actual_ledger_accounts_for_every_contact(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-buff-mult-scope-198.json").read_text())
        self.assertEqual(r["led_datasheet_sha256"],LED_SHA)
        self.assertEqual({c["ref"] for c in r["components"]},EXPECTED)
        self.assertEqual(r["counts"],{"components":32,"nets":27,"pin_contacts":124})
        contacts={(c["ref"],p["pin"]) for c in r["components"] for p in c["contacts"]}
        self.assertEqual(len(contacts),124)
        self.assertEqual(sum(r["contact_scope_counts"].values()),124)
        self.assertEqual(r["contact_scope_counts"]["indicator_branch_missing"],14)
        self.assertEqual(r["contact_scope_counts"]["decoupling_missing"],12)
        self.assertFalse(r["indicator_manufacturer_review"]["LED_SPICE_model_verified"])
        self.assertEqual(r["indicator_manufacturer_review"]["page_1_reviewed_polarity"]["green"],{"anode":2,"cathode":1})
        self.assertTrue(r["source_ledger_complete"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_missing_scope_cannot_be_inferred(self):
        self.assertEqual(role("U1","13","LED-1-2"),"indicator_branch_missing")
        self.assertEqual(role("U2","4","+12V"),"package_power_missing")
        with self.assertRaises(ValueError):role("unknown","1","GND")
        with self.assertRaises(ValueError):audit(b"wrong",b"wrong LED")
