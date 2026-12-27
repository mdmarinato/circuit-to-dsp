"""Exercise only numeric orchestration, without browsers, hosts or audio renders."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts import check_factory_trial as trial


class FactoryTrialNumericTests(unittest.TestCase):
    def test_numeric_mode_retains_journeys_but_omits_audition_assets(self):
        with TemporaryDirectory() as directory:
            out = Path(directory) / "trial"
            dpf = Path(directory) / "dpf"
            fixture = trial.ROOT / "fixtures/factory/two-reservoir-leveler.cir"
            commands = []

            def run(args, **kwargs):
                command = tuple(map(str, args))
                commands.append(command)
                if command[0] == "git":
                    return SimpleNamespace(stdout={
                        ("status", "--porcelain"): "",
                        ("rev-parse", "HEAD"): "test-commit",
                        ("rev-parse", "HEAD^{tree}"): "test-tree",
                    }[command[1:]])
                if command[1] == "scripts/check_plugin_handoff.py":
                    handoff = out / "browser-handoff" / "root"
                    handoff.mkdir(parents=True)
                    (handoff / "schmitt.cir").write_text("mock handoff\n")
                    (handoff / fixture.name).write_bytes(fixture.read_bytes())
                elif command[1] in {"scripts/check_schmitt_plugin.py",
                                    "scripts/check_leveler_plugin.py"}:
                    profile = "synth" if "schmitt" in command[1] else "effect"
                    (out / profile).mkdir()
                    (out / profile / "host.json").write_text('{"mock":true}\n')
                else:
                    self.fail(f"Unexpected subprocess {command!r}")

            def compressor(where, sdk, require_plugin):
                self.assertEqual((where, sdk, require_plugin),
                                 (out / "compressor", dpf, True))
                where.mkdir()
                # Hashing placeholders are not valid WAV or audio data.
                for name in ("dry.wav", "processed.wav"):
                    (where / name).write_bytes(b"diagnostic sentinel")
                return {"plugin": "mock host comparison", "max_pcm_lsb": 0}

            argv = ["trial", "--numeric-only", "--require-compressor-plugin",
                    "--dpf", str(dpf), "--out", str(out)]
            with (patch.object(sys, "argv", argv), patch.object(trial, "run", side_effect=run),
                  patch.object(trial, "compressor_trial", side_effect=compressor) as comp,
                  patch.object(trial, "render_leveler_demo") as audition,
                  redirect_stdout(StringIO())):
                trial.main()
            comp.assert_called_once_with(out / "compressor", dpf, True)
            audition.assert_not_called()
            self.assertIn((sys.executable, "scripts/check_schmitt_plugin.py",
                           "--dpf", str(dpf), "--fixture", str(out / "browser-handoff/root/schmitt.cir"),
                           "--out", str(out / "synth"), "--numeric-only"), commands)
            self.assertIn((sys.executable, "scripts/check_leveler_plugin.py",
                           "--dpf", str(dpf), "--out", str(out / "effect")), commands)
            record = json.loads((out / "trial.json").read_text())
            self.assertIs(record["numeric_only"], True)
            self.assertEqual(record["effect"], {
                "scope": "Studio handoff, mono 48 kHz CLAP/VST3 and C99; 44.1/96 kHz bypass"})
            self.assertEqual(record["compressor"]["max_pcm_lsb"], 0)
            self.assertEqual(record["pcm_diagnostics"], ["compressor/dry.wav", "compressor/processed.wav"])
            self.assertEqual(set(path for path in record["sha256"] if path.endswith(".wav")),
                             set(record["pcm_diagnostics"]))
            self.assertFalse(any("demo" in path for path in record["sha256"]))
            self.assertFalse(any("demo" in key for key in record["effect"]))


if __name__ == "__main__":
    unittest.main()
