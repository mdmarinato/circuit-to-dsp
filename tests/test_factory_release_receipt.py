"""A successful child check must not certify a different or unknown tree."""
import json
import os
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

    def receipt(self, child=lambda: None, *, browser="none"):
        real_run = subprocess.run
        self.children = []

        def run(command, *args, **kwargs):
            if command[0] == "git":
                return real_run(command, *args, **kwargs)
            self.assertNotIn("GIT_DIR", kwargs["env"])
            self.assertNotIn("GIT_WORK_TREE", kwargs["env"])
            self.children.append(command)
            if command[1:] == ["fixture-child"]:
                child()
            return subprocess.CompletedProcess(command, 0)

        with (patch.object(gate, "ROOT", self.root),
              patch.object(gate, "CHECKS", (("fixture", ("fixture-child",)),)),
              patch.object(gate, "BROWSER_CHECKS", ()),
              patch.object(gate.subprocess, "run", run),
              patch.object(sys, "argv", ["gate", "--out", str(self.out), "--browser", browser])):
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

    def test_dirty_initial_tree_skips_children_and_keeps_failed_receipt(self):
        self.file.write_text("already dirty\n")
        rc, evidence, identity = self.receipt(browser="both")
        self.assertEqual((1, "failed"), (rc, evidence["status"]))
        self.assertTrue(identity["before"]["worktree_dirty"])
        self.assertIsNone(identity["after"])
        self.assertEqual(evidence["browser_requested"], "both")
        self.assertEqual(evidence["browser_engines_run"], [])
        self.assertEqual(evidence["checks"], [identity])
        self.assertEqual(evidence["sha256"], {})
        self.assertEqual(self.children, [])

    def test_unverifiable_initial_tree_skips_children_and_keeps_failed_receipt(self):
        self.git("update-index", "--assume-unchanged", "tracked.txt")
        rc, evidence, identity = self.receipt()
        self.assertEqual((1, "failed"), (rc, evidence["status"]))
        self.assertIn("assume-unchanged", identity["before"]["error"])
        self.assertIsNone(identity["after"])
        self.assertEqual(evidence["checks"], [identity])
        self.assertEqual(self.children, [])

    def test_nonignored_in_checkout_output_is_refused_without_artifacts(self):
        self.out = self.root / "evidence"
        with self.assertRaises(SystemExit) as failure:
            self.receipt()
        self.assertEqual(failure.exception.code, 2)
        self.assertFalse(self.out.exists())
        self.assertEqual(self.children, [])
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_directory_ignore_rule_allows_in_checkout_output(self):
        (self.root / ".gitignore").write_text("/evidence/\n")
        self.git("add", ".gitignore")
        self.commit("allow receipts")
        self.out = self.root / "evidence"
        rc, evidence, identity = self.receipt()
        self.assertEqual((0, "software_only"), (rc, evidence["status"]))
        self.assertEqual(identity["before"], identity["after"])
        self.assertEqual(len(self.children), 4)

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

    def test_repository_local_env_cannot_redirect_clean_source_receipt(self):
        other = self.root.parent / "other"
        self.git("clone", "-q", str(self.root), str(other))
        self.file.write_text("dirty real checkout\n")
        with patch.dict(os.environ, {"GIT_DIR": str(other / ".git"),
                                     "GIT_WORK_TREE": str(other)}):
            rc, evidence, identity = self.receipt()
        self.assertEqual((1, "failed"), (rc, evidence["status"]))
        self.assertTrue(identity["before"]["worktree_dirty"])
        self.assertEqual(identity["before"]["git_head"], self.git("rev-parse", "HEAD"))

    def test_git_status_from_an_ancestor_is_not_this_source(self):
        inside = self.root / "inner"
        inside.mkdir()
        self.assertIn("worktree root", gate.source_state(inside)["error"])

    def test_linked_worktree_is_accepted(self):
        worktree = self.root.parent / "linked"
        self.git("worktree", "add", "-q", "--detach", str(worktree), "HEAD")
        self.assertTrue((worktree / ".git").is_file())
        state = gate.source_state(worktree)
        self.assertNotIn("error", state)
        self.assertEqual(state["git_head"], self.git("rev-parse", "HEAD"))
        self.assertFalse(state["worktree_dirty"])

    def test_index_flags_hide_tracked_changes_and_must_fail(self):
        for flag in ("assume-unchanged", "skip-worktree"):
            with self.subTest(flag=flag):
                self.git("update-index", "--" + flag, "tracked.txt")
                try:
                    self.file.write_text("change hidden from ordinary status\n")
                    self.assertEqual(self.git("status", "--porcelain"), "")
                    state = gate.source_state(self.root)
                    self.assertIn(flag, state["error"])
                    self.assertIsNone(state["worktree_dirty"])
                finally:
                    self.file.write_text("first\n")
                    self.git("update-index", "--no-" + flag, "tracked.txt")


if __name__ == "__main__":
    unittest.main()
