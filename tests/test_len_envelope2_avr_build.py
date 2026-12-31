"""Historical AVR compile receipt and strict pre-build archive identity."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from scripts.check_len_envelope2_avr_build import (
    ROOT, CORE_SHA, GCC_SHA, MANIFEST_SHA, FIRMWARE, HASHES, DEFINES, bound, check_manifest,
)


class LenEnvelope2AVRBuildTests(TestCase):
    def test_observed_compile_only_receipt(self):
        raw = (ROOT / "database/source-revision-audits/len-envelope2-avr-build-499.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "50a1f381c9945308e5de1e9d8d5d6ef846f044a06f39a683caea9f960c9c4eba")
        r = json.loads(raw)
        self.assertEqual(r["original_firmware_sha256"], {n: HASHES[n] for n in FIRMWARE})
        self.assertEqual(r["core_archive_sha256"], CORE_SHA)
        self.assertEqual(r["gcc_archive_sha256"], GCC_SHA)
        self.assertEqual(r["official_manifest_sha256"], MANIFEST_SHA)
        self.assertEqual(r["defines"], DEFINES)
        self.assertEqual(r["sections"], {".text": 13486, ".data": 126, ".bss": 274})
        self.assertEqual(r["core_objects"], 25)
        self.assertEqual(r["flash_hex_sha256"], "c9b20cbebb2ab322eae53c38df336833aa60d1fe45a068585f4ed29c717a2099")
        self.assertTrue(r["independent_flash_repeat_exact"])
        self.assertNotEqual(r["first_ELF_sha256"], r["second_ELF_sha256"])
        for key in ("original_sketch_modified", "ELF_debug_path_repeat_exact", "author_binary_identity_verified",
                    "AVR_execution_verified", "AVR_SPI_clock_verified", "AVR_interrupt_timing_verified",
                    "whole_circuit_DSP_qualified"):
            self.assertFalse(r[key])
        self.assertEqual(r["physical_fidelity"], "not_run")

    def test_wrong_archive_or_manifest_refuses_before_build(self):
        with TemporaryDirectory() as t:
            p = Path(t) / "input"
            p.write_bytes(b"not a pinned official archive")
            for digest in (CORE_SHA, GCC_SHA, MANIFEST_SHA):
                with self.assertRaisesRegex(ValueError, "Exact official input differs"):
                    bound(p, digest)
            with self.assertRaises(ValueError):
                check_manifest(p)
            bound(p, sha256(p.read_bytes()).hexdigest())
            alias = Path(t) / "alias"
            alias.symlink_to(p)
            with self.assertRaises(ValueError):
                bound(alias, sha256(p.read_bytes()).hexdigest())
