import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import verify_factory_receipt as verifier
from verify_factory_receipt import BROWSER_CHECKS, CHECKS, EXCLUDED, SCOPE, verify

HEAD, TREE = "a" * 40, "b" * 40


class TestFactoryReceipt(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.path = self.root / "qualification.json"

    def fixture(self, browser="none"):
        for path in self.root.iterdir():
            path.unlink()
        source = {"git_head": HEAD, "git_tree": TREE, "worktree_dirty": False}
        engines = {"none": [], "chromium": ["chromium"], "firefox": ["firefox"],
                   "both": ["chromium", "firefox"]}[browser]
        def check(name):
            log = f"{name}.log"
            (self.root / log).write_text("fixture\n")
            return {"name": name, "status": "passed", "log": log, "exit": 0}
        checks = [check(name) for name, _ in CHECKS]
        checks += [check(name) for name in ("keyboard_startup", "dynamics_wav", "matrix")]
        checks.append({"name": "raster_probe_correctness", "status": "passed",
                       "observations": {"draft_unavailable": 1}})
        self.root.joinpath("coverage.json").write_text(json.dumps(
            {"rows": [{"local_ocr_probe": {"stage": "draft_unavailable"}}]}))
        for engine in engines:
            for name, _ in BROWSER_CHECKS:
                if engine == "firefox" and name in ("loaded_divider", "generated_audio_ab"):
                    continue
                checks.append(check(f"{engine}_{name}"))
        checks.append({"name": "source_identity", "status": "passed",
                       "before": dict(source), "after": dict(source)})
        self.data = {"schema_version": 1, **source, "scope": SCOPE, "excluded": EXCLUDED,
                     "browser_requested": browser, "browser_engines_run": engines,
                     "status": "passed" if engines else "software_only", "checks": checks,
                     "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in self.root.iterdir()}}
        self.write()

    def write(self):
        self.path.write_text(json.dumps(self.data))

    def test_supported_policies(self):
        for browser, counts in [("none", 21), ("chromium", 39), ("firefox", 37), ("both", 55)]:
            with self.subTest(browser=browser):
                self.fixture(browser)
                result = verify(self.root, HEAD, TREE, browser)
                self.assertEqual(result["checks"], counts)
                self.assertEqual(result["receipt_status"], "software_only" if browser == "none" else "passed")
                self.assertEqual(result["authenticity"], "not_verified")

    def test_wrong_source_scope_or_misrepresented_none(self):
        self.fixture()
        for head, tree in [("c" * 40, TREE), (HEAD, "c" * 40), (HEAD[:7], TREE)]:
            with self.assertRaises(ValueError):
                verify(self.root, head, tree, "none")
        with self.assertRaises(ValueError):
            verify(self.root, HEAD, TREE, "chromium")
        self.data["status"] = "passed"
        self.write()
        with self.assertRaisesRegex(ValueError, "scope or status"):
            verify(self.root, HEAD, TREE, "none")

    def test_duplicate_json(self):
        self.fixture()
        self.path.write_text(self.path.read_text().replace('"exit": 0', '"exit": 1, "exit": 0', 1))
        with self.assertRaisesRegex(ValueError, "Duplicate JSON"):
            verify(self.root, HEAD, TREE, "none")

    def test_order_exit_dirty_and_raster_observations(self):
        for fault in ("order", "exit", "dirty", "raster"):
            with self.subTest(fault=fault):
                self.fixture("firefox")
                checks = self.data["checks"]
                if fault == "order":
                    checks[0], checks[1] = checks[1], checks[0]
                elif fault == "exit":
                    checks[0]["exit"] = False
                elif fault == "dirty":
                    checks[-1]["after"]["worktree_dirty"] = True
                else:
                    checks[19]["observations"]["draft_unavailable"] = 2
                self.write()
                with self.assertRaises(ValueError):
                    verify(self.root, HEAD, TREE, "firefox")

    def test_coverage_is_opened_once_for_digest_and_parse(self):
        self.fixture()
        opened = []
        original = verifier.open_regular

        def record(path):
            opened.append(path.name)
            return original(path)

        with patch.object(verifier, "open_regular", side_effect=record):
            verify(self.root, HEAD, TREE, "none")
        self.assertEqual(opened.count("coverage.json"), 1)

    def test_missing_extra_symlink_tamper_and_wrong_manifest(self):
        for fault in ("missing", "extra", "symlink", "tamper", "manifest"):
            with self.subTest(fault=fault):
                self.fixture()
                log = self.root / "topology.log"
                if fault == "missing":
                    log.unlink()
                elif fault == "extra":
                    (self.root / "other.log").touch()
                elif fault == "symlink":
                    log.unlink()
                    log.symlink_to(self.root / "matrix.log")  # matching fixture bytes
                elif fault == "tamper":
                    log.write_text("changed")
                else:
                    self.data["sha256"]["../topology.log"] = self.data["sha256"].pop("topology.log")
                    self.write()
                with self.assertRaises((ValueError, OSError)):
                    verify(self.root, HEAD, TREE, "none")
