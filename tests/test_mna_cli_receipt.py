"""An explicit MNA gate never replaces the existing checked export gate."""

from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from circuit2vult.automatic import convert
from scripts import check_mna_reduction as audit

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "examples/bridge_rc.cir"
CLI = ROOT / "circuit2vult/circuit2vult.py"


class GateTests(unittest.TestCase):
    def test_flag_cannot_be_silently_ignored_in_staged_mode(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)/"out"
            result = subprocess.run([sys.executable, str(CLI), str(DECK), "--mna-audit",
                                     "--stage", "extract", "--out", str(out)], cwd=ROOT,
                                    text=True, capture_output=True, timeout=30)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("requires automatic conversion", result.stderr)
            self.assertFalse(out.exists())

    def test_out_of_scope_and_other_model_options_refuse_before_export(self):
        with TemporaryDirectory() as tmp, patch("circuit2vult.automatic.compare_filter") as check:
            out = Path(tmp) / "out"
            for source, options in ((ROOT/"examples/diode_clipper.cir", {}),
                                    (DECK, {"wdf": True}), (DECK, {"opamp": (100, 1000)})):
                with self.subTest(source=source, options=options), self.assertRaises(ValueError):
                    convert(source, out, mna_audit=True, **options)
            self.assertFalse(out.exists())
            check.assert_not_called()

    def test_existing_check_failure_never_runs_experimental_gate(self):
        with TemporaryDirectory() as tmp, patch("circuit2vult.automatic.compare_filter",
                return_value=SimpleNamespace(passou=False, teste="test", detalhes={})) as check, \
                patch.object(audit, "compare_checked_product") as experimental:
            out = Path(tmp) / "out"
            report = convert(DECK, out, mna_audit=True)
            self.assertEqual(report["status"], "failed")
            self.assertNotIn("mna_audit", report)
            self.assertFalse(out.exists())
            check.assert_called_once()
            experimental.assert_not_called()

    def test_experimental_failure_or_blocker_preserves_destination(self):
        for outcome in ("failed", "blocked"):
            with self.subTest(outcome=outcome), TemporaryDirectory() as tmp, \
                    patch("circuit2vult.automatic.compare_filter",
                          return_value=SimpleNamespace(passou=True, teste="test", detalhes={})), \
                    patch.object(audit, "compare_checked_product",
                                 return_value={"status": outcome}):
                out = Path(tmp) / "out"
                out.mkdir()
                report = convert(DECK, out, mna_audit=True)
                self.assertEqual(report["status"], "failed" if outcome == "failed" else "unverified")
                self.assertEqual(report["mna_audit"]["status"], outcome)
                self.assertEqual(list(out.iterdir()), [])


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node"),
                     "Pinned Vult and Node required.")
class ReceiptTests(unittest.TestCase):
    def test_real_cli_receipt_binds_checked_bytes_and_does_not_change_default(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root/"checked"
            result = subprocess.run([sys.executable, str(CLI), str(DECK), "--mna-audit",
                                     "--out", str(out)], cwd=ROOT, text=True,
                                    capture_output=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(json.loads(result.stdout)["mna_audit"], "passed")
            report = json.loads((out/"report.json").read_text())
            self.assertEqual(report["status"], "passed")
            self.assertEqual(report["mna_audit"]["input_sha256"], sha256(DECK.read_bytes()).hexdigest())
            self.assertEqual(report["mna_audit"]["product_source_sha256"],
                             sha256((out/"Circuit.vult").read_bytes()).hexdigest())
            self.assertEqual(set(report["mna_audit"]["probes"]),
                             {"node:a", "node:out", "capacitor:c1", "capacitor:c2"})
            self.assertEqual(report["hardware"], "not_run")
            ordinary = root/"ordinary"
            default = convert(DECK, ordinary)
            self.assertEqual(default["status"], "passed")
            self.assertNotIn("mna_audit", default)
            self.assertEqual((out/"Circuit.vult").read_bytes(), (ordinary/"Circuit.vult").read_bytes())
            self.assertEqual((out/"circuit.cir").read_bytes(), (ordinary/"circuit.cir").read_bytes())
