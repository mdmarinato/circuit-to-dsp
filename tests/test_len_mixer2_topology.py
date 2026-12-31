import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_mixer2_topology import POTS,JACKS,SIGNAL,U1

ROOT=Path(__file__).resolve().parents[1]

class Mixer2TopologyTests(TestCase):
    def test_actual_complete_source_ledger_and_exact_detector_contacts(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-mixer2-topology-258.json").read_text())
        ledger={v["ref"]:v for v in r["ledger"]}
        self.assertEqual((len(ledger),sum(len(v["contacts"]) for v in ledger.values())),(82,226))
        self.assertEqual(sum(bool(v["contacts"]) for v in ledger.values()),71)
        for ref,contacts in (POTS|JACKS).items():self.assertEqual(ledger[ref]["contacts"],contacts)
        for ref,(value,a,b) in SIGNAL.items():
            self.assertEqual(ledger[ref]["contacts"],{"1":a,"2":b})
            self.assertEqual(ledger[ref]["value"],value)
        self.assertEqual(ledger["U1"]["contacts"],U1)
        self.assertEqual(r["pot_positions"],8)
        self.assertEqual(r["signal_compensation_capacitors_f"],[5.6e-12]*4)
        self.assertEqual(r["mating_pin_pairs"],18)
        self.assertTrue(r["indicator_detector_loading_retained"])
        self.assertEqual(len(r["negative_controls"]),5)
        self.assertTrue(all(v["refused"] for v in r["negative_controls"]))
        self.assertFalse(r["actual_indicator_qualified"])
        self.assertFalse(r["source_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
