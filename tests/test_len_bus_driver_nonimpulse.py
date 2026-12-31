import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_bus_driver_nonimpulse import stimulus,coeff,TONES,SETTLE,WINDOW,TAIL

ROOT=Path(__file__).resolve().parents[1]

class BusDriverNonimpulseTests(TestCase):
    def test_disjoint_synthetic_signals(self):
        x=stimulus()
        self.assertEqual(x.shape,(SETTLE+WINDOW+TAIL,2))
        np.testing.assert_array_equal(x[-TAIL:],0)
        for i,fs in enumerate(TONES):
            for f in fs:
                self.assertGreater(abs(coeff(x[:,i],f)),.02)
                self.assertLess(abs(coeff(x[:,1-i],f)),1e-12)

    def test_actual_causal_nonimpulse_independent_ports(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-bus-driver-nonimpulse-255.json").read_text())
        self.assertEqual(len(r["hosts"]),32)
        a=[v for v in r["observations"] if v["active"]];idle=[v for v in r["observations"] if not v["active"]]
        self.assertEqual((len(a),len(idle)),(240,912))
        for key in ("JS_absolute","native_absolute","JS_wire_relative","native_wire_relative"):
            self.assertTrue(all(v[key]["pass"] for v in a+idle))
            self.assertLess(max(v[key]["idle_v"] for v in idle),3e-9)
        for h in r["hosts"]:
            self.assertEqual(h["JS_partition_peak_v"],0)
            self.assertEqual(h["JS_superposition_peak_v"],0)
            self.assertEqual(h["native_superposition_peak_v"],0)
            self.assertTrue(h["native_reset_exact"] and h["bus_terminal_relation_exact"])
            self.assertLess(h["native_final64_peak_v"],1e-48)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertFalse(r["actual_vendor_model_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
