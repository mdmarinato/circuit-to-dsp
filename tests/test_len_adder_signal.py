"""Pinned source topology, not a physical TL07x device claim."""
from unittest import TestCase
import json
from pathlib import Path
from scripts.check_len_adder_signal_reference import deck,MASKS,LOADS,FREQS,INVENTORY

ROOT=Path(__file__).resolve().parents[1]

class LenAdderSignalTests(TestCase):
    def test_exact_compensation_and_remote_sense(self):
        source=deck("TL074-model","TL072-model",(True,False,True,False,True,False),2,12)
        self.assertIn("XOUT1 0 inv1 vplus vminus raw1 TL072",source)
        self.assertIn("RF1 out1 inv1 10k",source)
        self.assertIn("CCOMP1 raw1 inv1 5.6p",source)
        self.assertIn("RISO1 raw1 out1 270",source)
        self.assertIn("VNORM2 in2 0 0",source)
        self.assertIn("VS3 s3 0 AC 0",source)
        self.assertNotIn("VS2 s2",source)
        self.assertIn("XSUM2 0 sum2 vplus vminus neg2 TL074",source)
        self.assertIn("CCOMP2 raw2 inv2 5.6p",source)
        self.assertEqual(LOADS,(47000,100000))

    def test_native_graph_and_translated_reference_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-signal-202.json").read_text())
        self.assertEqual(r["tested_masks"],len(MASKS))
        self.assertEqual(r["output_AC_observations_per_variant"],2*len(MASKS)*6*len(FREQS)*2)
        self.assertEqual(r["source_counts"]["observed_contact_count"],176)
        self.assertEqual(r["source_counts"]["pinless_component_refs"],["A1"])
        self.assertGreater(r["max_phase_error_deg"],4)
        self.assertFalse(r["TL072_original_qualified"])
        self.assertFalse(r["TL074_original_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
