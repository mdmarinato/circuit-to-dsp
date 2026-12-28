"""Private evaluation reports must contain only aggregate counts."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw

from scripts import check_stock_photos as photos


class PhotoBenchmarkTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.manifest = self.root / "private-labels.csv"
        self.image = self.root / "private-sample.png"
        Image.new("RGB", (280, 96), "white").save(self.image)

    def labels(self, rows):
        self.manifest.write_text("path,mode,kind,value\n" + rows, encoding="utf-8-sig")

    def cli(self):
        return subprocess.run([sys.executable, photos.__file__, self.manifest], cwd=self.root,
                              text=True, capture_output=True, timeout=15)

    def test_local_band_and_blank_control(self):
        directory = self.root / "crops"
        directory.mkdir()
        image = Image.new("RGB", (380, 100), "#e8c995")
        draw = ImageDraw.Draw(image)
        for x, color in zip((70, 125, 180, 270), ("#804020", "black", "orange", "#c6a133")):
            draw.rectangle((x, 0, x + 15, 99), fill=color)
        image.save(directory / "private,band.jpg")
        self.labels('"crops/private,band.jpg",bands,R,10k\nprivate-sample.png,bands,,\n')
        result = self.cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("private", result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["total"], report["by_mode"]["bands"])
        self.assertEqual(report["total"]["correct"], 1)
        self.assertEqual(report["total"]["true_negatives"], 1)
        self.assertEqual(sum(report["total"].values()), 2)

    def test_positive_and_negative_outcomes_are_disjoint(self):
        self.labels("".join(f"private-sample.png,{row}\n" for row in (
            "capacitor,C,0.1uF", "chip,IC,TL074", "bands,R,10k", "smd,R,47", "chip,,", "bands,,"
        )))
        readings = [
            [{"kind": "C", "value": "100000p"}, {"kind": "C", "value": "100n"}],
            [{"kind": "IC", "value": "TL074A"}],
            [{"kind": "R", "value": "10000"}, {"kind": "R", "value": "47k"}],
            [], [{"kind": "D", "value": "1N4148"}], [],
        ]
        with patch.object(photos, "identify_part", side_effect=readings):
            report = photos.benchmark(self.manifest)
        self.assertEqual(report["total"], dict(correct=1, wrong=1, ambiguous=1, abstained=1,
                                               negative_false_positives=1, true_negatives=1))
        self.assertEqual(report["by_mode"]["chip"]["wrong"], 1)
        self.assertEqual(report["by_mode"]["chip"]["negative_false_positives"], 1)

    def test_invalid_inputs_never_count_as_abstentions(self):
        for row in ("", "private-sample.png,bands,R,", "private-sample.png,chip,C,10n",
                    "private-sample.png,invalid,,", "missing.png,bands,,",
                    f"{self.image},bands,,", "../outside.png,bands,,"):
            with self.subTest(row=row):
                self.labels(row)
                with self.assertRaises(ValueError):
                    photos.benchmark(self.manifest)

    def test_unreadable_image_does_not_disclose_paths_or_labels(self):
        self.image.write_bytes(b"invalid photo")
        self.labels("private-sample.png,chip,IC,SECRET123")
        result = self.cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("Line 2", result.stderr)
        for forbidden in ("private", "SECRET123", str(self.root), "Traceback"):
            self.assertNotIn(forbidden, result.stderr)
