from io import BytesIO
import json
from unittest import TestCase
from unittest.mock import patch
from zipfile import ZipFile
from scripts.export_scoped_bus_driver_source import archive,profiles,digest
class ScopedBusDriverSourceArchiveTests(TestCase):
    def test_exact_metadata_and_idle_only_unknown_gain(self):
        p=profiles();self.assertEqual(len(p),32);self.assertEqual(len({v["id"] for v in p}),32)
        self.assertEqual(sum(v["sustained_evidence"]["active_total"] for v in p),160)
        self.assertEqual(sum(v["sustained_evidence"]["idle_total"] for v in p),608)
        for v in p:
            self.assertEqual(len(v["output_observations"]),6);self.assertFalse(v["actual_power_qualified"])
            self.assertFalse(v["bus_interaction_qualified"]);self.assertEqual(v["physical_fidelity"],"not_run")
            e=v["sustained_evidence"]
            self.assertEqual(e["active_total"]+e["idle_total"],24)
            if not e["active_total"]:
                self.assertIsNone(e["max_gain_error_db"]);self.assertIsNone(e["max_phase_error_deg"])
    def test_deterministic_source_only_archive(self):
        with patch("scripts.export_scoped_bus_driver.native_executable",side_effect=AssertionError("No compiler permitted")):
            a=archive();self.assertEqual(a,archive())
        with ZipFile(BytesIO(a)) as z:
            m=json.loads(z.read("manifest.json"));self.assertFalse(m["archive_contains_executable"])
            self.assertEqual(len(m["profiles"]),32);self.assertEqual(len(m["files"]),35)
            self.assertEqual(set(z.namelist()),set(m["files"])|{"manifest.json"})
            for path,sha in m["files"].items():self.assertEqual(digest(z.read(path)),sha)
            for v in m["profiles"]:self.assertEqual(digest(z.read(v["source_path"])),v["original_host_identity"]["source_sha256"])
            self.assertTrue(all(v.external_attr>>16==0o100644 for v in z.infolist()))
