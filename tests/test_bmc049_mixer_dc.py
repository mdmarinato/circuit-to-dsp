import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc049_mixer_dc import ROOT,PRIOR,reference,LIMIT


class BMC049MixerDCTest(TestCase):
    def test_sign_and_ideal_guard(self):
        self.assertGreater(reference((0.,)*5,0.,100000.,(1.,0.,0.,0.,0.))[-1],0)
        self.assertLess(reference((1.,)*5,0.,100000.,(1.,0.,0.,0.,0.))[-1],0)
        self.assertEqual(reference((.5,)*5,0.,100000.,(1.,2.,3.,4.,5.))[-1],0)
        self.assertEqual(reference((0.,)*5,0.,100000.,(5.,)*5)[-2],25.)

    def test_receipt_keeps_guard_and_numerical_refusals(self):
        raw=(ROOT/"database/source-revision-audits/bmc049-mixer-dc-691.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"c4312ff3ce0eff3813bb0ccab958065881dfcc2a4bcbe0104517139c2e7391fa")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual((r["numeric_passes"],r["cases"],r["within_hypothetical_guard"]),(158,168,152))
        self.assertEqual(sum(row["numeric_pass"] and row["within_10V_hypothetical_guard"] for row in r["rows"]),152)
        for row in r["rows"]:
            want=reference(row["electrical_fractions"],row["hypothetical_source_resistance_ohm"],row["hypothetical_load_ohm"],row["forced_input_V"])
            self.assertEqual(want,row["ideal"])
            self.assertEqual(max(abs(a-b) for a,b in zip(row["measured"],want))<=LIMIT,row["numeric_pass"])
        self.assertGreater(r["extra_inversion_mutant_output_error_V"],1.9)
        self.assertFalse(r["physical_knob_direction_and_actual_board_polarity_qualified"])
        self.assertFalse(r["MX_expansion_qualified"])
