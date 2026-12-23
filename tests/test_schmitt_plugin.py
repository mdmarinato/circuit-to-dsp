"""Check bounded CLAP source generation without downloading DPF."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from circuit2vult.synth_upload import synth_artifacts
from circuit2vult.circuitjs_oscillator import oscillator_artifacts
from scripts.build_plugin import build, prepare_schmitt

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "fixtures/factory/schmitt-oscillator.cir"


class SchmittPluginGeneration(unittest.TestCase):
    def test_plugin_uses_exact_studio_voice_and_zero_audio_inputs(self):
        art = synth_artifacts(FIXTURE.read_bytes())
        with TemporaryDirectory() as dest:
            work = Path(dest)
            name = prepare_schmitt(FIXTURE, work)
            manifest = json.loads((work / (name + ".build.json")).read_bytes())
            voice = (work / "schmitt-generated.c").read_bytes()
            self.assertEqual(voice, art["voice_c_source"].encode("ascii"))
            self.assertEqual(sha256(voice).hexdigest(), manifest["generated_c99_sha256"])
            self.assertEqual(manifest["fourier_f32le_sha256"], art["keyboard_sha256"])
            self.assertEqual(manifest["source_sha256"], art["source_sha256"])
            self.assertEqual(manifest["format"], "clap")
            self.assertEqual(manifest["audio_inputs"], 0)
            self.assertIn("NUM_INPUTS 0", (work / "DistrhoPluginInfo.h").read_text())
            self.assertIn("WANT_MIDI_INPUT 1", (work / "DistrhoPluginInfo.h").read_text())

    def test_circuitjs_plugin_uses_the_buffered_studio_voice(self):
        fixture = ROOT / "fixtures/falstad/relaxation-oscillator.ctz"
        r = oscillator_artifacts(fixture.read_bytes(),compressed=True)
        with TemporaryDirectory() as dest:
            work = Path(dest)
            name = prepare_schmitt(fixture,work)
            manifest = json.loads((work / (name + ".build.json")).read_bytes())
            self.assertEqual(manifest["profile"],"generated_circuitjs_schmitt")
            self.assertEqual(manifest["voice_channel"],"Audio 2")
            self.assertEqual(manifest["source_sha256"],r["source_sha256"])
            self.assertEqual(manifest["decoded_sha256"],r["decoded_sha256"])
            self.assertEqual(manifest["fourier_f32le_sha256"],r["keyboard_sha256"])
            self.assertEqual((work / "schmitt-generated.c").read_text(),r["voice_c_source"])
            bad=work / "invalid.ctz"
            bad.write_text("invalid")
            with self.assertRaises(ValueError):
                prepare_schmitt(bad,work)

    def test_reject_raw_source_and_unrecognized_circuit(self):
        with TemporaryDirectory() as dest:
            work = Path(dest)
            source = work / "raw.c"
            source.write_text("double process(double x) { return x; }")
            with self.assertRaisesRegex(ValueError, "not C or Vult"):
                prepare_schmitt(source, work)
            invalid = ROOT / "fixtures/factory/two-reservoir-leveler.cir"
            with self.assertRaises(ValueError):
                prepare_schmitt(invalid, work)
            for flags in ({"editor": True}, {"stereo": True}, {"leveler": True}):
                with self.assertRaisesRegex(ValueError, "headless mono"):
                    build(FIXTURE, work, work, schmitt=True, **flags)
            self.assertEqual(list(work.iterdir()), [source])

    def test_original_variant_has_a_distinct_voice(self):
        with TemporaryDirectory() as dest:
            work = Path(dest)
            variant = ROOT / "fixtures/factory/schmitt-off-center.cir"
            first = prepare_schmitt(FIXTURE, work)
            second = prepare_schmitt(variant, work)
            self.assertNotEqual(first, second)
            a = json.loads((work / (first + ".build.json")).read_bytes())
            b = json.loads((work / (second + ".build.json")).read_bytes())
            self.assertNotEqual(a["fourier_f32le_sha256"], b["fourier_f32le_sha256"])
