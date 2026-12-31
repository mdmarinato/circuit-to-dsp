from copy import deepcopy
import json
from unittest import TestCase
from scripts.build_scoped_bus_driver_sources import OUT,build,encoded
class ScopedBusDriverSourcesTests(TestCase):
    def test_exact_sources_and_prior_physical_refusals(self):
        data=OUT.read_bytes();r=json.loads(data)
        self.assertEqual(encoded(r),data);self.assertEqual(len(r["profiles"]),32)
        self.assertEqual(sum(v["active_multitone"] for v in r["profiles"]),240)
        self.assertEqual(sum(v["idle_multitone"] for v in r["profiles"]),912)
        self.assertEqual(len(r["ports"]),6);self.assertEqual(r["latency_samples"],64)
        for key in ("whole_circuit_DSP_qualified","actual_vendor_model_qualified","actual_power_qualified","bus_interaction_qualified"):
            self.assertFalse(r[key])
        self.assertEqual(r["physical_fidelity"],"not_run")
    def test_changed_source_harness_or_population_refused(self):
        r=json.loads(OUT.read_bytes())
        for mutate in (lambda v:v["profiles"][0].update(source="invented"),lambda v:v.update(harness="invented"),lambda v:v["profiles"].pop()):
            altered=deepcopy(r);mutate(altered)
            with self.assertRaises(ValueError):build(altered)
