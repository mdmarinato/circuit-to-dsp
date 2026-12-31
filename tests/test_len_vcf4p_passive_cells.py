"""Exact measured passive-cell grid and topology mutation."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf4p_passive_cells import ROOT,NODES,STIMULI,Q_INJECTION


class LenVCF4PPassiveCellsTests(TestCase):
    def test_forced_resistive_cell_observations(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf4p-passive-cells-527.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"d8f21763bf4f60803205253420f5e5ff3a4c6773dca504c2e131b95ea8508055")
        r=json.loads(raw)
        self.assertEqual(r["probes"],list(NODES))
        self.assertEqual((len(r["rows"]),r["cases_passed"],r["observations"]),(12,12,72))
        self.assertEqual({tuple(x["forced_voltage_V"])for x in r["rows"]},set(STIMULI))
        self.assertEqual({x["conditional_Q_output_injection_A"]for x in r["rows"]},set(Q_INJECTION))
        self.assertLess(max(x["max_error_V"]for x in r["rows"]),1e-10)
        self.assertGreater(r["wrong_cell_D_ground_resistor_max_error_V"],.012)
        self.assertFalse(r["Q_injection_actual_device_current"])
        self.assertFalse(r["SSI2140_input_loading_model_included"])
        self.assertFalse(r["actual_filter_dynamics_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
