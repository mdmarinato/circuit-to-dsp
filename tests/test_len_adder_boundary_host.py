import json
from pathlib import Path
from unittest import TestCase

ROOT=Path(__file__).resolve().parents[1]

class AdderBoundaryHostTests(TestCase):
    def test_actual_causal_host_limits_and_prior_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-boundary-host-224.json").read_text())
        self.assertEqual((len(r["observations"]),len(r["hosts"])),(1152,24))
        for f,expected in ((1,180),(2,180),(4,252),(8,288)):
            rows=[v for v in r["observations"] if v["factor"]==f]
            self.assertEqual(len(rows),288)
            for k in ("JS_absolute","native_absolute","JS_wire_relative","native_wire_relative"):
                self.assertEqual(sum(v[k]["pass"] for v in rows),expected)
        for v in r["hosts"]:
            self.assertEqual(v["extra_latency_samples"],0 if v["factor"]==1 else 64)
            self.assertEqual(v["cross_bus"],0)
            self.assertEqual(v["JS_partition_peak"],0)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
