import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_adder_host import harness

ROOT=Path(__file__).resolve().parents[1]

class AdderHostTests(TestCase):
    def test_actual_hosts_preserve_failures_and_latency(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-host-208.json").read_text())
        self.assertEqual((len(r["observations"]),len(r["hosts"])),(384,8))
        for f,expected in ((1,60),(2,60),(4,84),(8,96)):
            rows=[v for v in r["observations"] if v["factor"]==f]
            self.assertEqual(len(rows),96)
            for key in ("JS_absolute","native_absolute","JS_wire_relative","native_wire_relative"):
                self.assertEqual(sum(v[key]["pass"] for v in rows),expected)
        for v in r["hosts"]:
            self.assertEqual(v["extra_latency_samples"],0 if v["factor"]==1 else 64)
            self.assertEqual(v["cross_bus"],0)
            self.assertEqual(v["JS_partition_peak"],0)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_host_declares_all_six_inputs(self):
        src=harness(8)
        self.assertIn("std::array<float,6>",src)
        self.assertIn("Circuit_route(ctx,float(in[0]),float(in[1]),float(in[2]),float(in[3]),float(in[4]),float(in[5]))",src)
