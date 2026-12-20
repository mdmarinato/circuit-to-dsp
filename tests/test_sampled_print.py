"""Exercise complete ID/value pairs and ambiguous low-resolution ink."""

from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import pdfplumber

from circuit2dsp.small_print import tiny_pairs
from scripts.check_degraded_scans import prepare_scan
from scripts.review_raster_rc import review_image
from test_vector_topology import vector_fixture


def read(resistance, capacitance, existing=None):
    vector = vector_fixture(scale=0.45)
    vector = vector.replace(b"(10k)", f"({resistance})".encode())
    vector = vector.replace(b"(100n)", f"({capacitance})".encode())
    with pdfplumber.open(BytesIO(vector)) as doc:
        image = (
            doc.pages[0].to_image(resolution=144, antialias=True).original.convert("L")
        )
    with TemporaryDirectory() as folder:
        path = Path(folder) / "scan.pdf"
        selection = {"symbol_region": [45, 32, 220, 119]}
        annotation = prepare_scan(path, image, selection, 96, 1, 0)
        preview = review_image(path, annotation)
        with pdfplumber.open(path) as doc:
            native = (
                doc.pages[0]
                .to_image(resolution=96, antialias=False)
                .original.convert("L")
            )

    parts = [
        {
            "kind": kind,
            "box": box,
            "fields": {
                "id": {"candidate": None, "readings": []},
                "value": {"candidate": existing, "readings": []},
            },
        }
        for kind, box in [("R", [75, 57, 114, 71]), ("C", [162, 100, 180, 108])]
    ]
    tiny_pairs(preview, parts, native=native)
    return [part["fields"] for part in parts]


class SampledPrintTests(unittest.TestCase):
    def test_native_pairs_and_score_evidence(self):
        for fields, name, value in zip(
            read("22k", "220n"), ["R1", "C1"], ["22k", "220n"]
        ):
            self.assertEqual(fields["id"]["candidate"], name)
            self.assertEqual(fields["value"]["candidate"], value)
            for field in fields.values():
                evidence = field["readings"][-1]
                self.assertEqual(evidence["pass"], "sampled_print")
                self.assertGreater(evidence["margin"], 0)

    def test_prefix_cannot_be_silently_lost(self):
        for r, c in [("4.2k", "1.7n"), ("1.1k", "9.2n")]:
            for fields, expected in zip(read(r, c), [r, c]):
                self.assertIn(fields["value"]["candidate"], (None, expected))

    def test_disagreement_keeps_the_existing_reading(self):
        fields = read("22k", "220n", "10k")[0]
        self.assertIsNone(fields["id"]["candidate"])
        self.assertEqual(fields["value"]["candidate"], "10k")
