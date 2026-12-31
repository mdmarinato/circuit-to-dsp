"""A causal sampled host must retain delay, wire control and refused rates."""
import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from circuit2dsp.len_buff_mult_fit import joint_source
from scripts.check_len_buff_mult_host import FIT,harness,js_render,native_render
from scripts.check_native_polyphase_host import native_executable
from scripts.check_oversampled_host_fidelity import partition

ROOT=Path(__file__).resolve().parents[1]

class LenBuffMultHostTest(TestCase):
    def test_actual_stream_and_wire(self):
        fits=json.loads(FIT.read_text())["fits"][:6]
        source=joint_source(fits,96000)
        x=np.zeros((257,2));x[0,0]=1
        js=js_render(source,x,2)
        self.assertLess(np.max(abs(js-js_render(source,x,2,partition(len(x))))),1e-12)
        wire=js_render(source,x,2,wire=True)
        self.assertEqual(int(np.argmax(abs(wire[:,0]))),64)
        with native_executable(source,96000,harness=harness(2)) as (exe,_):
            actual=native_render(exe,x)
            self.assertLess(np.max(abs(actual-js)),1e-7)
            self.assertLess(np.max(abs(native_render(exe,x,True)-wire)),1e-12)
            self.assertEqual(np.max(abs(actual[:,3:])),0)

    def test_preserved_absolute_failures_and_scope(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-buff-mult-host-194.json").read_text())
        self.assertEqual(r["observations_count"],336)
        self.assertEqual([a["native_absolute"]["passed"] for a in r["summary"]],[60,72,84,84])
        self.assertEqual([a["JS_absolute"]["passed"] for a in r["summary"]],[60,72,84,84])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
