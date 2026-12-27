"""Require honest coverage in the selected numerical lane."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
import unittest
from unittest.mock import Mock, patch

from scripts.check_numeric_preview import main, run, selection


def test_case(name):
    fake = Mock(spec=unittest.TestCase)
    fake.id.return_value = name
    return fake


class NumericPreviewTests(unittest.TestCase):
    def test_named_omissions_only(self):
        first, second = map(test_case, ("first", "second"))
        self.assertEqual(selection([first, second], {"second": "media"}), [first])
        with self.assertRaisesRegex(ValueError, "no longer matches"):
            selection([first], {"second": "media"})
        with self.assertRaisesRegex(ValueError, "No selected"):
            selection([second], {"second": "media"})

    def test_duplicates_cannot_inflate_coverage(self):
        with self.assertRaisesRegex(ValueError, "Duplicate test ID"):
            selection([test_case("same"), test_case("same")], {})

    def test_dirty_checkout_runs_no_tests(self):
        with patch("scripts.check_numeric_preview.source_state",
                   return_value={"worktree_dirty": True}), \
             patch("scripts.check_numeric_preview.unittest.TestLoader") as loader:
            result = run()
        loader.assert_not_called()
        self.assertEqual(result["status"], "failed")
        self.assertIs(result["complete_qualification"], False)
        self.assertIn("not clean", result["source_identity"]["reason"])


    def test_cli_preserves_pure_json_when_tests_print(self):
        def noisy_run():
            print("fixture: passed")
            return {"status": "passed", "complete_qualification": False}

        stdout, stderr = io.StringIO(), io.StringIO()
        with patch("scripts.check_numeric_preview.run", side_effect=noisy_run), \
             redirect_stdout(stdout), redirect_stderr(stderr):
            self.assertEqual(main(), 0)
        self.assertEqual(json.loads(stdout.getvalue()), {"status": "passed", "complete_qualification": False})
        self.assertEqual(stderr.getvalue(), "fixture: passed\n")
