"""Original DigiLFO historical toolchain compile-only identity."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_digilfo_avr_build import ROOT,CORE_SHA,GCC_SHA,MANIFEST_SHA,HASHES,FIRMWARE

class LenDigiLFOAVRBuildTest(TestCase):
    def test_exact_compile_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-digilfo-avr-build-568.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"c05788888b5c75a9f4669e1d52dc1e2fbc404bde81eabb805aa678a94754c7d6")
        r=json.loads(raw);self.assertEqual((r["core_archive_sha256"],r["gcc_archive_sha256"],r["official_manifest_sha256"]),(CORE_SHA,GCC_SHA,MANIFEST_SHA))
        self.assertEqual(r["original_firmware_sha256"],{n:HASHES[n]for n in FIRMWARE})
        self.assertEqual(r["sections"],{".text":6818,".data":152,".bss":285})
        self.assertEqual(r["frequency_hz"],16000000)
        self.assertEqual(r["flash_hex_sha256"],"97c7a71e7fc98af520a1cef8303698843dc2d55398f30b657b1d4f5be9ff9a09")
        self.assertTrue(r["independent_flash_repeat_exact"])
        self.assertFalse(r["author_binary_identity_verified"]);self.assertFalse(r["AVR_execution_verified"]);self.assertFalse(r["physical_fidelity"]!="not_run")
