"""The exact source's two fixed insertion states must not become mono aliases."""
import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from circuit2dsp.len_buff_mult_fit import external_source
from scripts.check_len_buff_mult_discrete import render
from scripts.check_len_buff_mult_host import FIT

ROOT=Path(__file__).resolve().parents[1]

class LenBuffMultExternalTest(TestCase):
    def test_actual_generated_normal_and_separate_routes(self):
        fits=json.loads(FIT.read_text())["fits"][:6]
        for mask in ((True,False),(False,True)):
            js,native=render(external_source(fits,192000,mask),64)
            self.assertLess(np.max(abs(js-native)),1e-7)
            if mask==(True,False):
                self.assertTrue(np.all(abs(js[0,0,:])>.9))
                self.assertEqual(np.max(abs(js[1])),0)
            else:
                self.assertEqual(np.max(abs(js[0])),0)
                self.assertEqual(np.max(abs(js[1,:,:3])),0)
                self.assertTrue(np.all(abs(js[1,0,3:])>.9))
        with self.assertRaises(ValueError):external_source(fits,192000,(1,0))

    def test_all_masks_recorded_as_restricted_signal_approximation(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-buff-mult-external-195.json").read_text())
        self.assertEqual(r["observation_count"],672)
        self.assertEqual([(s["count"],s["JS_passed"],s["native_passed"]) for s in r["summary"]],[(210,210,210),(462,462,462)])
        self.assertEqual(r["summary"][1]["native_max_error"],[0])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
