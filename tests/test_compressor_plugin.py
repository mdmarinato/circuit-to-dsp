"""Generation checks for the bounded compressor, without building a DPF bundle."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.build_plugin import build, generate


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "fixtures/factory/feedforward-compressor.cir"
EXPECTED_C = "5285012578505d44ad38f9381498105b0655cac27d49bffc70b6ffb34041d781"


class CompressorPluginGeneration(unittest.TestCase):
    def test_exact_emitted_c_abi_and_manifest(self):
        with TemporaryDirectory() as tmp:
            work = Path(tmp)
            name = generate(FIXTURE, work, compressor=True)
            recorded = json.loads((work / f"{name}.build.json").read_bytes())
            self.assertEqual(recorded["source_sha256"], sha256(FIXTURE.read_bytes()).hexdigest())
            source = (work / "compressor-generated.c").read_bytes()
            self.assertEqual(sha256(source).hexdigest(), EXPECTED_C)
            self.assertEqual(recorded["generated_c99_sha256"], EXPECTED_C)
            self.assertEqual(recorded["formats"], ["clap", "vst3"])
            self.assertEqual(recorded["profile"], "feed_forward_compressor")
            self.assertEqual(recorded["channels"], 1)
            self.assertEqual(recorded["processing_rate_hz"], 48000)
            self.assertEqual(recorded["other_rates"], "bypass")
            self.assertEqual(recorded["detector"], {"attack_ms": 10., "release_ms": 80.,
                                                   "threshold_volts": .25, "ratio": 4.})
            self.assertEqual(recorded["parameters"]["wet"], {"min": 0, "max": 1, "default": 1})
            self.assertEqual(recorded["parameters"]["input_gain"], {"min": 0, "max": 2, "default": 1})
            self.assertIn("typedef struct { double env, a, r; } CompressorState;", (work / "circuit.h").read_text())

    def test_variant_has_separate_id_and_bad_wiring_creates_no_code(self):
        with TemporaryDirectory() as tmp:
            work = Path(tmp)
            paths = [work / stage for stage in ("one", "two", "bad")]
            for stage in paths:
                stage.mkdir()
            deck = work / "bounded.cir"
            original = FIXTURE.read_bytes()
            deck.write_bytes(original)
            nominal = generate(deck, paths[0], compressor=True)
            deck.write_bytes(original.replace(b"/10000", b"/20000"))
            variant = generate(deck, paths[1], compressor=True)
            self.assertNotEqual(nominal, variant)
            self.assertNotEqual((paths[0] / "compressor-generated.c").read_bytes(),
                                (paths[1] / "compressor-generated.c").read_bytes())
            deck.write_bytes(original.replace(b"Bcharge 0 env", b"Bcharge env 0"))
            with self.assertRaisesRegex(ValueError, "directions"):
                generate(deck, paths[2], compressor=True)
            self.assertFalse(list(paths[2].iterdir()))

    def test_reject_c_stereo_editor_and_combined_modes(self):
        with TemporaryDirectory() as tmp:
            work = Path(tmp)
            with self.assertRaisesRegex(ValueError, "not C or Vult"):
                generate(Path("anything.c"), work, compressor=True)
            for extra in ({"stereo": True}, {"editor": True}):
                with self.assertRaisesRegex(ValueError, "headless mono"):
                    generate(FIXTURE, work, compressor=True, **extra)
            for mode in ({"leveler": True}, {"schmitt": True}):
                with self.assertRaisesRegex(ValueError, "one generated plugin profile"):
                    build(FIXTURE, work, work / "bad", compressor=True, **mode)
            self.assertFalse(list(work.iterdir()))
