import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_attenuverter_ideal_signal import audit,deck,expected,FRACTIONS
from scripts.spice_decks import ac_deck

ROOT=Path(__file__).resolve().parents[1]
AUDITS=ROOT/"database/source-revision-audits"

class AttenuverterIdealSignalTests(TestCase):
    def test_actual_signal_resistor_and_unit_contact_mutations_refuse(self):
        r=json.loads((AUDITS/"len-attenuverter-topology-229.json").read_text())
        audit(r["ledger"])
        part=next(v for v in r["ledger"] if v["ref"]=="R4")
        part["value"]="33K"
        with self.assertRaises(ValueError):audit(r["ledger"])
        part["value"]="33K2"
        amp=next(v for v in r["ledger"] if v["ref"]=="U2")
        amp["contacts"]["13"]="GND"
        with self.assertRaises(ValueError):audit(r["ledger"])
    def test_fixed_normal_states_and_explicit_ideal_reference(self):
        d=ac_deck(deck((False,False,False),FRACTIONS[0],1))
        self.assertIn("VPLUS5 refp 0 DC 5",d)
        self.assertIn("VN1 in1 refp 0",d)
        self.assertIn("VN2 in2 in1 0",d)
        self.assertIn("VNOUT1 norm1 out1 0",d)
        self.assertNotIn("RLOAD1 out1",d)
        np.testing.assert_allclose(expected((False,False,False),FRACTIONS[0],1),0)
        self.assertEqual(expected((True,True,True),FRACTIONS[0],1)[1],0)
        self.assertNotEqual(expected((True,True,False),FRACTIONS[0],1)[1],0)
    def test_independent_actual_ideal_ac_observations(self):
        r=json.loads((AUDITS/"len-attenuverter-ideal-signal-230.json").read_text())
        self.assertEqual((r["basis_cases"],r["AC_output_observations"],r["passed"]),(48,672,48))
        self.assertLess(r["max_complex_error_v"],1e-6)
        self.assertEqual(len({(v["jack1_patched"],v["jack3_patched"],v["jack2_patched"],
                               tuple(v["gain_fraction_from_ground"]),v["driver"]) for v in r["results"]}),48)
        self.assertFalse(r["actual_reference_qualified"])
        self.assertFalse(r["actual_TL074_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
