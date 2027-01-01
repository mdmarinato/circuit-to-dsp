"""The full verification environment must supply exact numerical reference tools."""
import importlib.metadata
from pathlib import Path
from unittest import TestCase

ROOT=Path(__file__).resolve().parents[1]


class ReviewNumericDependencyTests(TestCase):
    def test_pinned_review_dependencies(self):
        review=(ROOT/"requirements-review.txt").read_text().splitlines()
        base=(ROOT/"requirements.txt").read_text().splitlines()
        for name,version in (("scipy","1.17.0"),("mpmath","1.3.0"),("PyMuPDF","1.26.6")):
            self.assertIn(f"{name}=={version}",review)
            self.assertNotIn(f"{name}=={version}",base)
            self.assertEqual(importlib.metadata.version(name),version)
