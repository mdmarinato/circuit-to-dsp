"""Preserve frequency mapping gaps and actual generated joint state."""
import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from circuit2dsp.len_buff_mult_fit import coefficients,joint_source
from scripts.check_len_buff_mult_discrete import render

ROOT=Path(__file__).resolve().parents[1]

class LenBuffMultDiscreteTest(TestCase):
    def test_actual_compiled_short_impulse(self):
        fits=json.loads((ROOT/"database/source-revision-audits/len-buff-mult-fit-192.json").read_text())["fits"][:6]
        js,native=render(joint_source(fits,48000),64)
        self.assertLess(np.max(np.abs(js-native)),1e-7)
        self.assertEqual(np.max(abs(js[0,:,3:])),0)
        self.assertEqual(np.max(abs(native[1,:,:3])),0)
        for i,f in enumerate(fits):
            g,p=coefficients(f["gain"],f["pole_hz"],48000)
            self.assertAlmostEqual(js[i//3,0,i],g,11)
            self.assertAlmostEqual(js[i//3,1,i],g*(1+p),11)
        with self.assertRaises(ValueError):joint_source(fits[::-1],48000)
        with self.assertRaises(ValueError):coefficients(1,0,48000)

    def test_recorded_nominal_and_mapped_outcomes(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-buff-mult-discrete-193.json").read_text())
        self.assertEqual(r["observation_count"],408)
        self.assertEqual([x["nominal"]["native_passed"] for x in r["rates"]],[60,72,96,108])
        self.assertEqual([x["mapped"]["native_passed"] for x in r["rates"]],[72,84,96,96])
        self.assertTrue(all(x["mapped"]["compared"]==x["mapped"]["native_passed"] for x in r["rates"]))
        self.assertFalse(r["original_vendor_model_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
