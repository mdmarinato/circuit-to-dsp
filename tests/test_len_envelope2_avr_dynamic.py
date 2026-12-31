"""Bound actual sequential dynamic sustain interval and reference agreement."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_envelope2_avr_dynamic import ROOT, ELF_SHA, LIB_SHA, MV, NEW_MV


class LenEnvelope2AVRDynamicTests(TestCase):
    def test_sequential_actual_state_boundaries(self):
        raw=(ROOT/"database/source-revision-audits/len-envelope2-avr-dynamic-505.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"959bb85491bf8baec0af4f3f3a729474aa36e8f56b67618d53586a00115c04f2")
        r=json.loads(raw);o=r["observed"]
        self.assertEqual(r["exact_ELF_sha256"],ELF_SHA)
        self.assertEqual(r["simavr_library_sha256"],LIB_SHA)
        self.assertEqual(r["initial_control_mV"],MV)
        self.assertEqual(r["updated_control_mV"],NEW_MV)
        self.assertEqual(r["harness_source_sha256"],sha256((ROOT/"scripts/len_envelope2_avr_dynamic_probe.c").read_bytes()).hexdigest())
        self.assertEqual((o["compared_frames"],o["exact_SPI_lane_comparisons"],o["exact_RAM_state_vectors"],o["exact_RAM_scalar_comparisons"]),(2500,5000,10000,90000))
        self.assertEqual(o["sequential_sustain_updates"],[{"entry_cycle":2413961,"frame":517,"lane":0,"sustain":1224},
                        {"entry_cycle":2415561,"frame":519,"lane":1,"sustain":2452}])
        self.assertEqual(o["simultaneous_update_mutant_different_frames"],2)
        self.assertEqual(o["ADC_register_observations"],32)
        self.assertTrue(r["repeat_exact"])
        self.assertFalse(r["all_parameter_writes_atomic_verified"])
        self.assertFalse(r["all_deadlines_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
