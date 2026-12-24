"""Parser negatives for the opt-in Ardour smoke; these do not launch a DAW."""
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from scripts.check_ardour_leveler_session import NAME, UID, envelope_trace, module_identity, numeric_trace


def trace(mode, values):
    return "\n".join([
        *(f"WET_TRACE {frame} {value} {value}" for frame, value in
          zip((1024, 2048, 3072), values)),
        f"WET_ENVELOPE {mode} {UID} 48000",
    ])


PLAY = trace("Play", ("0.520833313", "0.734375000", "0.750000000"))
OFF = trace("Off", ("1.000000000",) * 3)


class ArdourTraceTests(unittest.TestCase):
    def test_positive_modes(self):
        self.assertEqual(envelope_trace(PLAY, "Play")[3072], 0.75)
        self.assertEqual(envelope_trace(OFF, "Off")[3072], 1.0)

    def test_wrong_mode_or_substituted_trace(self):
        for log in (PLAY, PLAY.replace("ENVELOPE Play", "ENVELOPE Off")):
            with self.subTest(log=log), self.assertRaises(ValueError):
                envelope_trace(log, "Off")
        with self.assertRaises(ValueError):
            envelope_trace(OFF.replace("ENVELOPE Off", "ENVELOPE Play"), "Play")

    def test_missing_duplicate_and_wrong_frames(self):
        lines = PLAY.splitlines()
        for log in ("\n".join(lines[1:]), PLAY + "\n" + lines[0],
                    PLAY.replace(" 1024 ", " 1025 "), PLAY + "\n" + lines[-1]):
            with self.subTest(log=log), self.assertRaises(ValueError):
                envelope_trace(log, "Play")

    def test_marker_order_and_extra_identity(self):
        first, second, third, identity = PLAY.splitlines()
        for lines in ((second, first, third, identity), (identity, first, second, third),
                      (first, second, third, identity, identity.replace("Play", "Off"))):
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                envelope_trace("\n".join(lines), "Play")

    def test_bad_numeric_tokens_and_disagreement(self):
        for value in ("nan", "inf", "0.520000000", "0.520833313 extra"):
            log = PLAY.replace("0.520833313", value, 1)
            with self.subTest(log=log), self.assertRaises(ValueError):
                envelope_trace(log, "Play")

    def test_bounds_progress_and_settle(self):
        for values in (("0.300000000", "0.734375000", "0.750000000"),
                       ("0.680000000", "0.680000000", "0.750000000"),
                       ("0.520833313", "0.734375000", "0.740000000")):
            with self.subTest(values=values), self.assertRaises(ValueError):
                envelope_trace(trace("Play", values), "Play")

    def test_identity_and_rate(self):
        for log in (PLAY.replace(UID, "0" * 32), PLAY.replace("48000", "44100")):
            with self.subTest(log=log), self.assertRaises(ValueError):
                envelope_trace(log, "Play")


class ArdourNumericTraceTests(unittest.TestCase):
    def test_three_distinct_behaviors(self):
        for rate, mode, level in (
            (48000, "active", ".205"),
            (48000, "host-bypass", ".5"),
            (44100, "active", ".5"),
            (96000, "active", ".5"),
        ):
            line = f"C2D_NUMERIC reopen {mode} {rate} 19200 {level} {level}"
            self.assertEqual(numeric_trace(line, "reopen", rate, mode)["last_block_min"], float(level))

    def test_no_false_pass_on_silence_stale_probe_or_wrong_level(self):
        prefix = "C2D_NUMERIC reopen active 48000 "
        for body in ("19200 0 0", "100 .205 .205", "19200 .5 .5",
                     "19200 nan nan", "19200 .3 .2", "19200 .205"):
            with self.subTest(body=body), self.assertRaises(ValueError):
                numeric_trace(prefix + body, "reopen", 48000, "active")
        line = prefix + "19200 .205 .205"
        with self.assertRaises(ValueError):
            numeric_trace(line + "\n" + line, "reopen", 48000, "active")
        with self.assertRaises(ValueError):
            numeric_trace(line, "reopen", 44100, "active")


    def test_pattern_requires_order_and_active_processing(self):
        for rate, mode in ((44100, "active"), (96000, "active"), (48000, "host-bypass")):
            prefix = f"C2D_NUMERIC reopen {mode} {rate} 16384 "
            valid = prefix + "-.5 .5 1024 0"
            self.assertEqual(numeric_trace(valid, "reopen", rate, mode, pattern=True)[
                "sample_mismatches"], 0)
            for body in ("-.5 .5 1024 1", "-.5 .5 1024 -1", "-.5 .5 1024 1025",
                         "-.5 .5 1 0", "-.5 .5", "0 0 1024 0", "nan .5 1024 0"):
                with self.subTest(body=body), self.assertRaises(ValueError):
                    numeric_trace(prefix + body, "reopen", rate, mode, pattern=True)
        prefix = "C2D_NUMERIC save active 48000 16384 "
        self.assertEqual(numeric_trace(prefix + "-.2 .25 1024 896", "save", 48000,
                                       "active", pattern=True)["block_frames"], 1024)
        for body in ("-.5 .5 1024 0", "-.5 .5 1024 1", ".1 .2 1024 1024"):
            with self.subTest(body=body), self.assertRaises(ValueError):
                numeric_trace(prefix + body, "save", 48000, "active", pattern=True)


class ArdourModuleIdentityTests(unittest.TestCase):
    def test_digest_and_identity_distinguish_same_bytes_on_another_inode(self):
        with TemporaryDirectory() as work:
            a, b = Path(work) / "source", Path(work) / "staged"
            for path in (a, b):
                path.write_bytes(b"same bytes")
            self.assertEqual(module_identity(a)[0], module_identity(b)[0])
            self.assertNotEqual(module_identity(a)[2], module_identity(b)[2])
            b.write_bytes(b"other bytes")
            self.assertNotEqual(module_identity(a)[0], module_identity(b)[0])

    def test_symlink_is_not_a_module(self):
        with TemporaryDirectory() as work:
            source, link = Path(work) / "source", Path(work) / "link"
            source.write_bytes(b"trusted module")
            link.symlink_to(source)
            with self.assertRaises(ValueError):
                module_identity(link)

    @unittest.skipUnless(platform.system() == "Linux"
                         and platform.machine() == "x86_64",
                         "the smoke accepts Linux x86-64 only")
    def test_wrong_digest_aborts_before_output_or_host_launch(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            bundle = root / f"{NAME}.vst3"
            module = bundle / "Contents" / "x86_64-linux" / f"{NAME}.so"
            module.parent.mkdir(parents=True)
            module.write_bytes(b"not a loadable module")
            sentinel = root / "host-launched"
            host = root / "host"
            host.write_text(f'#!/bin/sh\ntouch "{sentinel}"\n')
            host.chmod(0o700)
            out = root / "unused-out"
            result = subprocess.run(
                [sys.executable, "scripts/check_ardour_leveler_session.py",
                 "--ardlua", str(host), "--scanner", str(host), "--bundle", str(bundle),
                 "--out", str(out), "--module-sha256", "0" * 64],
                capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("module SHA-256 differs", result.stderr)
            self.assertFalse(out.exists())
            self.assertFalse(sentinel.exists())
