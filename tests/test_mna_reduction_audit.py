"""Offline audit entry point does not introduce a new conversion profile."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import check_mna_reduction as audit

ROOT = Path(__file__).resolve().parents[1]
DECK = b"C1 in middle 47n\nC2 middle out 68n\nR1 middle 0 10k\nR2 out 0 20k\n"


class ScopeTests(unittest.TestCase):
    def test_refuses_new_topologies_before_any_export(self):
        for raw in (
            b"D1 in out DSI\nR1 out 0 1k\nC1 out 0 10n\n",
            DECK+b"C3 in out 1n\n",
            b"C1 in out 47n\nC2 out in 1n\nR1 out 0 10k\n",
            b"C1 in out 47n\nR1 out x 10k\n",
        ):
            with self.subTest(raw=raw), patch.object(audit,"convert") as convert:
                with self.assertRaises(ValueError):
                    audit.run(raw)
                convert.assert_not_called()


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node"),
                     "Pinned Vult and Node required.")
class OfflineAuditTests(unittest.TestCase):
    def test_module_cli_reports_all_probes_and_preserves_input(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"owned.cir"
            path.write_bytes(DECK)
            result = subprocess.run([sys.executable,"-m","scripts.check_mna_reduction",str(path)],
                                    cwd=ROOT,capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["status"],"passed")
            self.assertEqual(set(report["probes"]),{"node:middle","node:out",
                                                    "capacitor:c1","capacitor:c2"})
            self.assertTrue(all(p["passed"] for p in report["probes"].values()))
            self.assertEqual(path.read_bytes(),DECK)
            self.assertEqual(list(Path(tmp).iterdir()),[path])

    def test_mutated_compiled_probe_cannot_pass(self):
        original = audit.render_filter
        def without_internal(source, stimulus):
            audio, digest = original(source,stimulus)
            if "Experimental" in source:
                audio = audio*0
            return audio,digest
        with patch.object(audit,"render_filter",side_effect=without_internal):
            report = audit.run(DECK)
        self.assertEqual(report["status"],"failed")
        self.assertFalse(report["probes"]["node:middle"]["passed"])
