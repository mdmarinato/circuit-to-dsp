"""The comparison must not trade one working input for another."""

import unittest
from copy import deepcopy

from scripts.compare_scans import compare


def row(name, exact=True):
    return {
        "case": name,
        "dpi": 96,
        "contrast": 1,
        "rotation_degrees": 0,
        "source_sha256": "original",
        "raster_pdf_sha256": "raster",
        "expected_values": {},
        "expected_pins": {},
        "selection": {},
        "correct_export": exact,
        "negative_control": False,
        "false_acceptance": False,
        "reviewed_correct_export": True,
        "reviewed_false_acceptance": False,
    }


class CompareScans(unittest.TestCase):
    def setUp(self):
        self.before = {
            "cases": [row("a"), row("b", False)],
            "held_out": {"cases": [row("extra")]},
            "tesseract": "5",
            "rapidocr_enabled": False,
        }
        self.after = deepcopy(self.before)

    def test_improvement_and_offsetting_loss(self):
        self.after["cases"].reverse()
        self.after["cases"][0]["correct_export"] = True
        lines, failures = compare(self.before, self.after)
        self.assertIn("exact 1 -> 2/2", lines[0])
        self.assertFalse(failures)
        self.after["cases"][1]["correct_export"] = False
        self.assertEqual(len(compare(self.before, self.after)[1]), 1)

    def test_unsafe_control_or_failed_review(self):
        self.after["held_out"]["cases"][0]["reviewed_correct_export"] = False
        control = dict(
            row("open", False),
            negative_control=True,
            negative_control_blocked=True,
            reviewed_negative_control_blocked=True,
        )
        self.before["cases"].append(control)
        self.after["cases"].append(dict(control, negative_control_blocked=False))
        self.assertEqual(len(compare(self.before, self.after)[1]), 2)

    def test_reject_mixed_inputs(self):
        for field in (
            "selection",
            "raster_pdf_sha256",
            "expected_pins",
            "source_sha256",
        ):
            after = deepcopy(self.before)
            after["cases"][0][field] = "different"
            with self.assertRaisesRegex(ValueError, field):
                compare(self.before, after)
        self.after["cases"].pop()
        with self.assertRaisesRegex(ValueError, "case sets"):
            compare(self.before, self.after)
        self.after["cases"].append(row("a"))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            compare(self.before, self.after)
