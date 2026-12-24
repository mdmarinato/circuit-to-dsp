"""A successful child check must not certify a different or unknown tree."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import check_factory_release as gate


class FactoryReceiptTests(unittest.TestCase):
    def setUp(self):
        scratch = self.enterContext(TemporaryDirectory())
        self.root = Path(scratch) / "repo"
        self.root.mkdir()
        self.out = Path(scratch) / "evidence"
        self.file = self.root / "tracked.txt"
        self.git("init", "-q")
        self.file.write_text("first\n")
        self.commit("initial")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root).decode().strip()

    def commit(self, message):
        self.git("add", "tracked.txt")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "commit", "-qm", message)

    def receipt(self, child=lambda: None):
        real_run = subprocess.run

        def run(command, *args, **kwargs):
            if command[0] == "git":
                return real_run(command, *args, **kwargs)
            if command[1:] == ["fixture-child"]:
                child()
            return subprocess.CompletedProcess(command, 0)

        with (patch.object(gate, "ROOT", self.root),
              patch.object(gate, "CHECKS", (("fixture", ("fixture-child",)),)),
              patch.object(gate, "BROWSER_CHECKS", ()),
              patch.object(gate.subprocess, "run", run),
              patch.object(sys, "argv", ["gate", "--out", str(self.out), "--browser", "none"])):
            exit_code = gate.main()
        data = json.loads((self.out / "qualification.json").read_text())
        identity = next(check for check in data["checks"] if check["name"] == "source_identity")
        return exit_code, data, identity

    def test_unchanged_clean_tree_keeps_software_only_receipt(self):
        rc, evidence, identity = self.receipt()
        self.assertEqual((0, "software_only", "passed"),
                         (rc, evidence["status"], identity["status"]))
        self.assertEqual(evidence["git_head"], self.git("rev-parse", "HEAD"))
        self.assertEqual(evidence["git_tree"], self.git("rev-parse", "HEAD^{tree}"))
        self.assertEqual(identity["before"], identity["after"])

    def test_tracked_mutation_after_initial_snapshot_fails_receipt(self):
        rc, evidence, identity = self.receipt(lambda: self.file.write_text("other\n"))
        self.assertEqual((1, "failed", "failed"),
                         (rc, evidence["status"], identity["status"]))
        self.assertFalse(identity["before"]["worktree_dirty"])
        self.assertTrue(identity["after"]["worktree_dirty"])
        self.assertEqual(evidence["checks"][0]["status"], "passed")

    def test_commit_transition_with_same_tree_fails_receipt(self):
        rc, evidence, identity = self.receipt(lambda: self.git(
            "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
            "commit", "--allow-empty", "-qm", "same tree new commit"))
        self.assertEqual((1, "failed"), (rc, evidence["status"]))
        self.assertFalse(identity["after"]["worktree_dirty"])
        self.assertEqual(identity["before"]["git_tree"], identity["after"]["git_tree"])
        self.assertNotEqual(identity["before"]["git_head"], identity["after"]["git_head"])

    def test_git_error_after_child_run_fails_receipt(self):
        rc, evidence, identity = self.receipt(
            lambda: (self.root / ".git").rename(self.root.parent / "metadata"))
        self.assertEqual((1, "failed"), (rc, evidence["status"]))
        self.assertIn("error", identity["after"])
        self.assertIsNone(identity["after"]["worktree_dirty"])


if __name__ == "__main__":
    unittest.main()
