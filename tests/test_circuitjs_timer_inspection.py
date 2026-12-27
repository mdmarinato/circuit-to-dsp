"""Check digest-only gating without distributing the original vendor drawing."""

from hashlib import sha256
import unittest
from unittest.mock import patch

from circuit2vult.circuitjs_oscillator import circuitjs_read_only_report, studio_circuitjs_import
from circuit2vult.circuitjs_timer_feedback import timer_feedback_inspection
from test_circuitjs import compress_drawing

SYNTHETIC = b"$ 1 0.000005 5 64 7 50\n165 0 0 16 0 6 0\n"


class TimerInspectionTest(unittest.TestCase):
    def test_non_catalog_drawings_cannot_pick_up_the_metadata(self):
        self.assertIsNone(timer_feedback_inspection(SYNTHETIC, SYNTHETIC.decode()))
        self.assertIsNone(circuitjs_read_only_report(SYNTHETIC))

    def test_digest_binding_and_no_render(self):
        synthetic_digest = sha256(SYNTHETIC).hexdigest()
        zipped = compress_drawing(SYNTHETIC)
        with patch("circuit2vult.circuitjs_timer_feedback.DRAWING_SHA256", synthetic_digest), \
             patch("circuit2vult.circuitjs_oscillator._preview", side_effect=AssertionError("No rendering")):
            for raw, compressed in ((SYNTHETIC, False), (zipped, True)):
                with self.subTest(compressed=compressed):
                    graph, result = studio_circuitjs_import(raw, compressed=compressed)
                    self.assertIsNone(graph)
                    self.assertEqual(result["kind"], "circuitjs_timer_feedback_inspection")
                    report = result["inspection"]
                    self.assertEqual(report["source_sha256"], sha256(raw).hexdigest())
                    self.assertEqual(report["decoded_sha256"], synthetic_digest)
                    self.assertFalse(report["timer"]["discharge_pin_connected"])
                    self.assertFalse(report["export_ready"])
                    self.assertFalse(report["simulation_executed"])
            self.assertEqual(circuitjs_read_only_report(SYNTHETIC)["inspection"]["decoded_sha256"],
                             synthetic_digest)
            self.assertIsNone(circuitjs_read_only_report(SYNTHETIC + b"\n"))
