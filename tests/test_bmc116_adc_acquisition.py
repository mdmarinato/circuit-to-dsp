"""Conditional sampling hold settling is not a firmware timing assertion."""
import json
from unittest import TestCase
import numpy as np
from scripts.check_bmc116_adc_acquisition import ROOT,reference,EXT,HALF_LSB
class BMC116ADCAcquisitionTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc116-adc-acquisition-1097.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"]),(12,11))
        for q in r["rows"]:
            w=reference(q["forced_input_v"],q["imposed_prior_hold_v"],q["source_external_cap_f"])
            e=float(np.max(abs(w-np.array(q["actual_v"]))))
            self.assertEqual(q["numeric_pass"],e<=r["limit_v"])
            self.assertEqual(q["hold_within_half_lsb_reference"],[bool(abs(x-q["forced_input_v"])<=HALF_LSB)for x in w[:,1]])
        self.assertFalse(r["actual_PIC_acquisition_schedule_switch_resistance_operating_state_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_source_cap_charge_sharing(self):
        w=reference(5.,0.,EXT)
        u=reference(5.,0.,0.)
        self.assertGreater(abs(w[3,1]-5),HALF_LSB)
        self.assertLess(abs(u[3,1]-5),HALF_LSB)
