from io import BytesIO
import json
from unittest import TestCase
from unittest.mock import patch
from zipfile import ZipFile
from scripts.export_scoped_attenuverter_source import archive,profiles,digest

class ScopedAttenuverterSourceArchiveTests(TestCase):
    def test_exact_inventory_idle_only_not_zero_error(self):
        p=profiles();self.assertEqual(len(p),48);self.assertEqual(len({v["id"] for v in p}),48)
        self.assertEqual(sum(v["sustained_evidence"]["active_total"] for v in p),132)
        self.assertEqual(sum(v["sustained_evidence"]["idle_total"] for v in p),252)
        for v in p:
            self.assertFalse(v["whole_circuit_DSP_qualified"]);self.assertFalse(v["DC_offset_qualified"])
            self.assertEqual(v["physical_fidelity"],"not_run")
            e=v["sustained_evidence"]
            self.assertEqual(e["active_total"]+e["idle_total"],8)
            if not e["active_total"]:
                self.assertIsNone(e["max_gain_error_db"]);self.assertIsNone(e["max_phase_error_deg"])
            self.assertEqual(v["external_output_load_ohm"][0],100000 if v["jack_mask_J1_J3_J2"][2] else None)

    def test_deterministic_exact_source_only_archive_never_compiles(self):
        with patch("scripts.export_scoped_attenuverter.native_executable",side_effect=AssertionError("No compiler allowed")):
            a=archive();self.assertEqual(a,archive())
        with ZipFile(BytesIO(a)) as z:
            m=json.loads(z.read("manifest.json"));self.assertFalse(m["archive_contains_executable"])
            self.assertEqual(len(m["profiles"]),48);self.assertEqual(len(m["files"]),51)
            self.assertEqual(set(z.namelist()),set(m["files"])|{"manifest.json"})
            for path,sha in m["files"].items():self.assertEqual(digest(z.read(path)),sha)
            for v in m["profiles"]:
                self.assertEqual(digest(z.read(v["source_path"])),v["original_host_identity"]["source_sha256"])
            self.assertTrue(all(v.external_attr>>16==0o100644 for v in z.infolist()))
