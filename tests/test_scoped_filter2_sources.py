from copy import deepcopy
import json
from unittest import TestCase
from scripts.build_scoped_filter2_sources import OUT,build,encoded
class ScopedFilter2SourceTests(TestCase):
    def test_exact_two_profiles_and_original_refusals(self):
        r=json.loads(OUT.read_bytes())
        self.assertEqual(encoded(r),OUT.read_bytes())
        self.assertEqual([p["Q_resistance_fraction"] for p in r["profiles"]],[.2,.8])
        self.assertEqual(sum(p["original_short_settle_refusals"] for p in r["profiles"]),8)
        self.assertEqual(r["observed_settle_samples"],48000)
        self.assertFalse(r["short_settle_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertFalse(r["actual_vendor_model_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
    def test_changed_source_harness_population_refused(self):
        r=json.loads(OUT.read_bytes())
        for mutate in (lambda v:v["profiles"][0].update(source="invented"),
                       lambda v:v.update(harness="invented"),
                       lambda v:v["profiles"].pop(),
                       lambda v:v["profiles"][1].update(Q_resistance_fraction=.2)):
            altered=deepcopy(r);mutate(altered)
            with self.assertRaises(ValueError):build(altered)
