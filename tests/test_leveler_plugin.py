"""Generation checks without DPF or installing a plugin."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from circuit2vult.memory_factory import compile_leveler, emit_leveler_c
from scripts.build_plugin import generate

ROOT=Path(__file__).resolve().parents[1]
FIXTURE=ROOT/"fixtures/factory/two-reservoir-leveler.cir"


class LevelerPluginGeneration(unittest.TestCase):
    def test_native_payload_is_the_exact_studio_c99(self):
        raw=FIXTURE.read_bytes()
        c99=emit_leveler_c(compile_leveler(raw)).encode("ascii")
        self.assertEqual(sha256(c99).hexdigest(),"3fbc9db6900764c4e9ef03197340d5d59a68ef0e58acd54525eb8ee9c10a98ac")
        with TemporaryDirectory() as dest:
            work=Path(dest)
            name=generate(FIXTURE,work,leveler=True)
            manifest=json.loads((work/(name+".build.json")).read_bytes())
            self.assertEqual(manifest["source_sha256"],sha256(raw).hexdigest())
            self.assertEqual(manifest["generated_c99_sha256"],sha256(c99).hexdigest())
            self.assertEqual(manifest["processing_rate_hz"],48000)
            self.assertEqual(manifest["other_rates"],"bypass")
            self.assertEqual((work/"leveler-generated.c").read_bytes(),c99)
            self.assertIn("FILES_DSP = Processor.cpp leveler-generated.c",(work/"Makefile").read_text())
            self.assertIn('extern "C"',(work/"circuit.h").read_text())

    def test_variant_changes_build_identity_and_wrong_topology_fails_closed(self):
        with TemporaryDirectory() as dest:
            work=Path(dest)
            stages=[work/name for name in ("first","second","rejected")]
            for stage in stages:
                stage.mkdir()
            original=work/"two-reservoir-leveler.cir"
            raw=FIXTURE.read_bytes()
            original.write_bytes(raw)
            first=generate(original,stages[0],leveler=True)
            original.write_bytes(raw.replace(b"650k",b"1meg"))
            second=generate(original,stages[1],leveler=True)
            self.assertNotEqual(first,second)
            original.write_bytes(raw.replace(b"Rslow rect slow",b"Rslow fast slow"))
            with self.assertRaises(ValueError):
                generate(original,stages[2],leveler=True)
            self.assertFalse(list(stages[2].iterdir()))

    def test_no_raw_c_or_unqualified_leveler_configuration(self):
        with TemporaryDirectory() as dest:
            work=Path(dest)
            source=work/"effect.c"
            source.write_text("float process(float v) { return v; }")
            with self.assertRaisesRegex(ValueError,"not C or Vult"):
                generate(source,work,leveler=True)
            for override in ({"stereo":True},{"editor":True}):
                with self.assertRaisesRegex(ValueError,"headless mono"):
                    generate(FIXTURE,work,leveler=True,**override)
            self.assertEqual(list(work.iterdir()),[source])
