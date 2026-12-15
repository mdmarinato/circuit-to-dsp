"""Check provenance and local indexing without a network dependency."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts.prepare_handwriting import FIXTURES, annotations, group_layouts, verified


class SourceTests(TestCase):
    def test_manifest_and_manual_reference(self):
        entries = json.loads((FIXTURES / "sources.json").read_text())
        sources = {item["file"]: item for item in entries}
        self.assertEqual(len(entries), len(sources))
        self.assertEqual(len(entries), len({item["sha256"] for item in entries}))
        for name, item in sources.items():
            self.assertEqual(Path(name).name, name)
            self.assertRegex(item["sha256"], r"^[a-f0-9]{64}$")
            self.assertRegex(
                item["url"], r"^https://raw\.githubusercontent\.com/[^/]+/[^/]+/[a-f0-9]{40}/"
            )
        reference = json.loads((FIXTURES / "parallel-rlc.json").read_text())
        for name, centers in reference["centers_px"].items():
            self.assertIn(name, sources)
            self.assertCountEqual(centers, [row.split()[0] for row in reference["netlist"]])

    def test_corrupt_download_is_not_cached(self):
        source = {
            "file": "a.jpg",
            "url": "https://example.org/a.jpg",
            "sha256": sha256(b"original").hexdigest(),
        }
        with TemporaryDirectory() as folder, patch("subprocess.check_output", return_value=b"changed"):
            path = Path(folder) / source["file"]
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                verified(Path(folder), source, True)
            self.assertFalse(path.exists())
            path.write_bytes(b"original")
            self.assertEqual(verified(Path(folder), source, False), b"original")
            path.write_bytes(b"truncated")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                verified(Path(folder), source, False)

    def test_raw_categories_and_normalized_boxes(self):
        self.assertEqual(annotations("5 0.5 0.5 1 1\n"), [[5, 0.5, 0.5, 1, 1]])
        for line in ("", "6 .5 .5 1 1", "0 .5 .5 1", "1 nan .5 .1 .1", "2 .2 .2 .5 .5", "1 .5 .5 .5 0"):
            with self.subTest(line=line), self.assertRaises(ValueError):
                annotations(line)

    def test_grouping_ignores_position_scale_rotation_and_annotation_order(self):
        def drawing(key, points, split="reserved"):
            return dict(
                sha256=key,
                split=split,
                size=[200, 100],
                boxes=[[c, x / 200, y / 100, 0.01, 0.02] for c, x, y in points],
            )

        original = [(1, 10, 10), (2, 50, 10), (1, 50, 40)]
        records = [
            drawing("b", original, "development"),
            drawing("a", [(c, 110 - y * 2, 2 * x - 5) for c, x, y in reversed(original)]),
            drawing("c", [(1, 10, 10), (2, 50, 10), (1, 50, 16)]),
            drawing("d", [(1, 10, 10), (1, 50, 10), (1, 50, 40)]),
            drawing("e", original[:2]),
            dict(sha256="f", split="reserved"),
        ]
        group_layouts(records)
        self.assertEqual(
            [x["split"] for x in records],
            ["development", "quarantine", "reserved", "reserved", "unclassified", "unclassified"],
        )
        self.assertEqual(records[0]["layout_group"], records[1]["layout_group"])
        self.assertNotEqual(records[0]["layout_group"], records[2]["layout_group"])
        self.assertNotEqual(records[0]["layout_group"], records[3]["layout_group"])
        self.assertEqual(records[0]["layout_group"], "a")
