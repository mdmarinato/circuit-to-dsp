from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.build_scoped_attenuverter_sources import OUT,build,encoded,verified,RECEIPTS

class ScopedAttenuverterSourcesTests(TestCase):
    def test_frozen_exact_population_and_all_original_gates(self):
        data=OUT.read_bytes();frozen=json.loads(data)
        self.assertEqual(encoded(frozen),data)
        self.assertEqual(len(frozen["profiles"]),48)
        self.assertEqual(sum(v["active_rows"] for v in frozen["profiles"]),924)
        self.assertEqual(sum(v["idle_rows"] for v in frozen["profiles"]),1764)
        self.assertEqual(frozen["latency_samples"],64)
        self.assertFalse(frozen["whole_circuit_DSP_qualified"])
        self.assertFalse(frozen["actual_reference_qualified"])
        self.assertEqual(frozen["physical_fidelity"],"not_run")

    def test_changed_source_harness_duplicate_or_missing_profile_refused(self):
        frozen=json.loads(OUT.read_bytes())
        for mutation in (lambda v:v["profiles"][0].update(source="invented"),
                         lambda v:v.update(harness="invented"),
                         lambda v:v["profiles"].pop(),
                         lambda v:v["profiles"].__setitem__(0,v["profiles"][1])):
            altered=deepcopy(frozen);mutation(altered)
            with self.assertRaises(ValueError):build(altered)

    def test_pinned_receipt_tampering_refused(self):
        name=next(iter(RECEIPTS))
        with TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/"database/source-revision-audits"/name;p.parent.mkdir(parents=True)
            p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"Exact receipt differs"):verified(name,root)
