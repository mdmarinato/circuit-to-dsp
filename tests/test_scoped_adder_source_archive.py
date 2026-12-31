import io
import json
from hashlib import sha256
from unittest import TestCase
from unittest.mock import patch
from zipfile import ZipFile
from scripts.export_scoped_adder_source import archive,profiles,parse_profile


class ScopedAdderSourceArchiveTests(TestCase):
    def test_exact_metadata_and_source_only_archive_determinism(self):
        entries=profiles()
        self.assertEqual(len(entries),6)
        self.assertEqual(len({v["id"] for v in entries}),6)
        for v in entries:
            self.assertEqual((v["inputs"],v["outputs"],v["latency_samples"]),(6,2,64))
            self.assertFalse(v["whole_circuit_DSP_qualified"])
            self.assertEqual(v["source_completeness"],"partial")
        a=archive(entries[0]["id"])
        self.assertEqual(a,archive(entries[0]["id"]))
        with ZipFile(io.BytesIO(a)) as z:
            self.assertEqual(set(z.namelist()),{"Circuit.vult","host.cpp","vultin.h","README.md","manifest.json"})
            m=json.loads(z.read("manifest.json"))
            self.assertFalse(m["archive_contains_executable"])
            for name,digest in m["files"].items():self.assertEqual(sha256(z.read(name)).hexdigest(),digest)
            self.assertEqual(sha256(z.read("Circuit.vult")).hexdigest(),m["original_host_identity"]["source_sha256"])
            self.assertEqual(sha256(z.read("host.cpp")).hexdigest(),m["original_host_identity"]["harness_sha256"])

    def test_unknown_id_and_no_compiler(self):
        for v in ("../adder-12-470-5600-100000","adder-12-471-5600-100000","adder-12-470-5600-100000.exe"):
            with self.assertRaisesRegex(ValueError,"Unknown scoped"):parse_profile(v)
        with patch("scripts.export_scoped_adder.native_executable",side_effect=AssertionError("No compile")):
            self.assertTrue(archive("adder-12-470-5600-100000"))

    def test_per_profile_actual_sustained_evidence_is_not_hardware(self):
        for p in profiles():
            e=p["sustained_evidence"]
            self.assertEqual((e["active_passed"],e["active_total"],e["idle_passed"],e["idle_total"]),(12,12,12,12))
            self.assertLessEqual(e["max_gain_error_db"],.001)
            self.assertLessEqual(e["max_phase_error_deg"],.05)
            self.assertLessEqual(e["max_idle_v_per_unit"],1e-8)
            self.assertEqual(e["hardware"],"not_run")
