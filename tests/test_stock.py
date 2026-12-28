"""Reviewed stock matches individual model requirements, never a hardware guarantee."""

from decimal import Decimal
from io import BytesIO
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageFont

from circuit2dsp.stock import identify_part, inventory, plan, read_photo


class StockTests(unittest.TestCase):
    def test_portable_skill_example(self):
        skill = Path(__file__).resolve().parents[1] / "skills/circuit2dsp-stock/SKILL.md"
        csv = skill.read_text().split("```csv\n", 1)[1].split("```", 1)[0]
        self.assertEqual(inventory(csv).total(), 7)
        matches = {r["id"] for r in plan(csv) if not r["missing"] and not r["note"]}
        self.assertEqual(matches, {"rc-low-pass", "rc-high-pass"})

    def test_equivalent_values_add_only_within_a_type(self):
        counts = inventory("\ufeffType,Value,Qty\r\nR,4k7,2\r\nr;4700;3\ntype,value,qty\nVR 4.7k 1\nC 0.1µF 3\nC 100n 1")
        self.assertEqual(counts, {
            ("r", Decimal("4700")): 5,
            ("vr", Decimal("4700")): 1,
            ("c", Decimal("1e-7")): 4,
        })

    def test_resistor_values_match_the_netlist_grammar(self):
        self.assertEqual(inventory("R R47 1\nVR 47R 2"), inventory("R 0.47 1\nVR 47 2"))

    def test_invalid_row_rejects_the_entire_list(self):
        for row in ("R 4,7", "R 1M 1", "C 4R7 1", "R 0 1", "R 10k", "R 10k -1", "R 10k 0",
                    "L 1m 2.5", "R 10k 1000000", "C 0,1u 2", "R 10k 2 extra"):
            with self.subTest(row=row), self.assertRaisesRegex(ValueError, "Line 2"):
                inventory("R 10k 1\n" + row)
        with self.assertRaises(ValueError):
            inventory("type,value,qty\n")

    def test_independent_models_and_repeated_parts(self):
        rows = {row["id"]: row for row in plan("R 10000 1\nC 0.1uF 1\nC 20n 1\nC 5n 1")}
        for name in ("rc-low-pass", "rc-high-pass"):
            self.assertEqual(rows[name]["missing"], 0)
            self.assertFalse(rows[name]["note"])
        sallen = rows["sallen-key"]
        self.assertEqual(sallen["missing"], 1)
        self.assertIn({"name": "R 10k", "need": 2, "have": 1, "short": 1}, sallen["parts"])
        self.assertIn("O1", sallen["note"])

    def test_known_parts_do_not_complete_partial_models(self):
        rows = {row["id"]: row for row in plan(
            "R 100k 1\nR 1k 1\nVR 100k 1\nR 10k 2\nC 39n 1\nR 4k7 1\nC 3.3n 1\nR 5k6 1\nR 10k 1"
        )}
        for name in ("monotron-delay", "relaxation-oscillator"):
            self.assertEqual(rows[name]["missing"], 0)
            self.assertTrue(rows[name]["note"])
        self.assertFalse(rows["cgs26"]["parts"])
        self.assertTrue(rows["bmc011"]["note"])

    def test_three_animator_cells_and_exact_chip_names(self):
        row = next(r for r in plan("IC tl074 2\nIC TL074A 1\nD 1N4148 3") if r["id"] == "bmc011")
        parts = {p["name"]: p for p in row["parts"]}
        self.assertEqual(parts["IC TL074"]["short"], 1)
        self.assertEqual(parts["D 1N4148"]["short"], 0)
        self.assertEqual(parts["R 100k"]["need"], 13)
        self.assertEqual(parts["VR 1meg"]["need"], 3)
        self.assertNotIn("R 1G", parts)


class PhotoTests(unittest.TestCase):
    @staticmethod
    def printed_list():
        photo = Image.new("RGB", (510, 180), "ivory")
        ImageDraw.Draw(photo).multiline_text(
            (35, 20), "R 10k 2\nC 100n 3", font=ImageFont.load_default(44), fill="black", spacing=15
        )
        data = BytesIO()
        photo.save(data, "JPEG", quality=85)
        return data.getvalue()

    @unittest.skipUnless(shutil.which("tesseract"), "requires Tesseract with English data")
    def test_printed_jpeg_returns_reviewable_text(self):
        draft = read_photo(self.printed_list())
        self.assertEqual("".join(draft.split()), "R10k2C100n3")

    def test_part_photo_requires_known_mode_and_valid_image(self):
        with self.assertRaisesRegex(ValueError, "component type"):
            identify_part(self.printed_list(), "auto")
        with self.assertRaisesRegex(ValueError, "JPEG or PNG"):
            identify_part(b"unreadable", "bands")

    def test_invalid_photo_and_unavailable_ocr(self):
        with patch("circuit2dsp.stock.subprocess.run", side_effect=FileNotFoundError) as run:
            with self.assertRaises(ValueError):
                read_photo(b"not an image")
            run.assert_not_called()
            with self.assertRaisesRegex(ValueError, "OCR unavailable"):
                read_photo(self.printed_list())

    def test_blank_ocr_is_not_inventory(self):
        with patch("circuit2dsp.stock.subprocess.run") as run:
            run.return_value.stdout = b"  \n"
            with self.assertRaises(ValueError):
                read_photo(self.printed_list())
