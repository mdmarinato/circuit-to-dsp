"""Verify schematic evidence independently of simulation and export."""

import json
from io import BytesIO
from pathlib import Path
from unittest import TestCase

from PIL import Image, ImageDraw
from test_passive_scan import ladder

from circuit2dsp.inspection import inspect_drawing
from circuit2dsp.inspection_labels import labels, value_si
from circuit2dsp.inspection_raster import raster_report
from circuit2dsp.inspection_wires import trace_wires

ROOT = Path(__file__).resolve().parents[1]


def drawing_bytes(image):
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def controls_and_active_devices():
    image = Image.new("L", (450, 300), 255)
    draw = ImageDraw.Draw(image)

    def line(*points):
        draw.line(list(points), fill=0, width=2)

    for index, throws in enumerate(((50,), (122, 158))):
        y = 50 + 90 * index
        line((15, y), (70, y))
        line((70, y), (109, y - 18))
        for x, row in [(70, y)] + [(115, b) for b in throws]:
            if x > 100:
                line((x, row), (180, row))
            draw.ellipse((x - 5, row - 5, x + 5, row + 5), outline=0, width=2, fill=255)
    draw.polygon([(250, 30), (312, 60), (250, 90)], outline=0, width=2)
    line((200, 42), (250, 42))
    line((200, 78), (250, 78))
    line((312, 60), (392, 60))
    draw.polygon([(250, 115), (276, 130), (250, 145)], outline=0, width=2)
    line((205, 130), (250, 130))
    line((276, 115), (276, 145))
    line((276, 130), (390, 130))
    line((50, 230), (405, 230))
    line((100, 180), (100, 285))
    line((355, 180), (355, 285))
    draw.ellipse((349, 224, 361, 236), fill=0)
    return image


class InspectionTests(TestCase):
    def test_mixed_devices_and_crossings(self):
        result = raster_report(controls_and_active_devices(), ocr=False)
        parts = {p["kind"]: p for p in result["components"]}
        for kind, count in {"switch": 2, "selector": 3, "diode": 2, "op-amp": 3}.items():
            contacts = {pin["net"] for pin in parts[kind]["pins"]}
            self.assertNotIn(None, contacts)
            self.assertEqual(len(contacts), count)
        self.assertCountEqual([p["type"] for p in result["contacts"]], ["junction", "crossing"])

    def test_wiper_requires_arrow(self):
        image = Image.new("L", (190, 150), 255)
        draw = ImageDraw.Draw(image)
        draw.rectangle((70, 59, 102, 71), outline=0, width=2)
        for line in [[(15, 65), (70, 65)], [(102, 65), (165, 65)], [(86, 60), (86, 12)]]:
            draw.line(line, fill=0, width=2)
        [plain] = raster_report(image, ocr=False)["components"]
        self.assertEqual(plain["kind"], "resistor")
        draw.line([(80, 52), (86, 59), (92, 52)], fill=0, width=2)
        [pot] = raster_report(image, ocr=False)["components"]
        self.assertEqual(pot["kind"], "potentiometer")
        self.assertEqual(len({pin["net"] for pin in pot["pins"]}), 3)
        self.assertEqual(pot["pins"][-1]["role"], "wiper candidate")

    def test_transistor_and_four_pin_connector(self):
        im = Image.new("L", (320, 240), 255)
        draw = ImageDraw.Draw(im)
        draw.ellipse((62, 92, 138, 168), outline=0, width=3)
        for line in [
            [(15, 130), (93, 130)],
            [(93, 111), (93, 149)],
            [(93, 122), (114, 108), (114, 55)],
            [(93, 138), (114, 151), (114, 207)],
        ]:
            draw.line(line, fill=0, width=2)
        for y in [50, 80, 110, 140]:
            draw.line([(226, y), (288, y)], fill=0, width=2)
            draw.ellipse((220, y - 6, 232, y + 6), outline=0, width=2, fill=255)
        parts = {s["kind"]: s for s in raster_report(im, ocr=False)["components"]}
        for kind, count in [("transistor", 3), ("connector", 4)]:
            nets = {pin["net"] for pin in parts[kind]["pins"]}
            self.assertEqual(len(nets), count)
            self.assertNotIn(None, nets)

    def test_rail_and_control_references(self):
        tokens = [
            "SW12",
            "SPDT",
            "PB2",
            "CN1",
            "VR5",
            "4k7",
            "VCC",
            "GND",
            "Q1",
            "2SC4617",
            "U2",
            "LM324",
        ]
        parts, rails = labels(
            [{"text": name, "box": [0, 10 * i, 18, 10 * i + 8]} for i, name in enumerate(tokens)]
        )
        self.assertEqual(
            [p["kind"] for p in parts],
            ["selector", "pushbutton", "connector", "potentiometer", "transistor", "op-amp"],
        )
        self.assertEqual(parts[3]["value_si"], 4700)
        self.assertEqual([r["label"] for r in rails], ["VCC", "GND"])

    def test_resistor_caption_near_capacitor(self):
        parts, _ = labels([
            {"text": token, "box": [0, y, 18, y + 8]}
            for token, y in [("C1", 0), ("4R7", 9), ("R47", 20)]
        ])
        capacitor, resistor = parts
        self.assertNotIn("value_si", capacitor)
        self.assertEqual(resistor["id"], "R47")
        self.assertEqual(resistor["value_si"], 4.7)

    def test_unit_context(self):
        for text, kind, expected in [
            ("47R", "resistor", 47),
            ("4R7", "resistor", 4.7),
            ("2M2", "resistor", 2.2e6),
            ("0,47µF", "capacitor", 0.47e-6),
            ("220pF", "capacitor", 220e-12),
            ("10mH", "inductor", 0.01),
        ]:
            self.assertAlmostEqual(value_si(text, kind), expected, delta=expected * 1e-10)
        for token in ["2M", "470pF", "7..2", "0.4.7k", "1e990"]:
            self.assertIsNone(value_si(token, "resistor"))

    def test_open_edges_stay_separate(self):
        graph = trace_wires(
            [[1, 10, 25, 10], [29, 10, 60, 10]], [], lambda x, y: False, tolerance=1, gap_limit=6
        )
        self.assertEqual(len({w["net"] for w in graph["wires"]}), 2)
        self.assertEqual(graph["possible_gaps"][0]["width"], 4)

    def test_kicad_passive_and_active(self):
        for name, kinds in [
            ("series_rlc", ["resistor", "inductor", "capacitor"]),
            ("sallen_key", ["resistor", "resistor", "capacitor", "capacitor", "op-amp"]),
        ]:
            result = inspect_drawing((ROOT / "fixtures/kicad" / (name + ".pdf")).read_bytes())
            self.assertCountEqual([item["kind"] for item in result["components"]], kinds)
            for item in result["components"]:
                self.assertEqual(len(item["pins"]), 3 if item["kind"] == "op-amp" else 2)
                self.assertTrue(all(pin["net"] for pin in item["pins"]))
            self.assertNotIn("netlist", result)
            self.assertEqual(result["status"], "needs_review")

    def test_original_korg_pdf(self):
        result = inspect_drawing((ROOT / "examples/monotron_DELAY_sch.pdf").read_bytes())
        parts = {item["id"]: item for item in result["components"] if item.get("id")}
        topology = []
        for name, expected in [("R71", 4700), ("C21", 3300e-12), ("R73", 5600)]:
            self.assertAlmostEqual(parts[name]["value_si"], expected, delta=expected * 1e-10)
            nets = {p["net"] for p in parts[name]["pins"]}
            self.assertNotIn(None, nets)
            self.assertEqual(len(nets), 2)
            topology.append(nets)
        self.assertEqual(len(set.union(*topology)), 3)
        self.assertEqual(len(set.intersection(*topology)), 0)
        for name in ("F1", "F2", "F3"):
            self.assertEqual(parts[name]["text"], "2SK433")
            pins = parts[name]["pins"]
            self.assertEqual([p["role"] for p in pins], ["drain", "gate", "source"])
            self.assertEqual(len({p["net"] for p in pins if p["net"]}), 3)
        self.assertNotEqual(parts["IC3B"].get("text"), "2SK433")
        _, gate, source = parts["F3"]["pins"]
        self.assertEqual(gate["net"], parts["Q13"]["pins"][2]["net"])
        self.assertEqual(source["net"], parts["IC4C"]["pins"][1]["net"])
        pins = parts["IC5"]["pins"]
        self.assertEqual([p["role"] for p in pins], list(map(str, range(1, 17))))
        self.assertEqual(pins[2]["net"], pins[3]["net"])
        self.assertEqual(len({p["net"] for p in pins if p["net"]}), 15)
        self.assertEqual(parts["IC4D"]["kind"], "op-amp")
        self.assertEqual(parts["Q12"]["text"], "2SC4617")
        self.assertEqual(len(parts["Q12"]["pins"]), 3)
        self.assertEqual(parts["D1"]["kind"], "diode")
        self.assertEqual(parts["VR6A"]["value_si"], 100000)
        self.assertEqual(parts["SW1A"]["kind"], "switch")
        self.assertEqual(parts["CN3"]["kind"], "connector")
        self.assertNotIn("source", result)
        self.assertTrue(any(p["label"] == "ground symbol" and p["net"] for p in result["ports"]))
        json.dumps(result, allow_nan=False)

    def test_automatic_readings_and_review_gate(self):
        result = inspect_drawing(drawing_bytes(ladder()))
        self.assertEqual(result["mode"], "passive scan")
        self.assertEqual(
            {p["id"]: p["text"] for p in result["components"]},
            {"C1": "220n", "C2": "47n", "R1": "4.7k", "R2": "22k"},
        )
        self.assertNotIn("draft_review", result)

    def test_page_selection_and_limits(self):
        data = (ROOT / "examples/loaded_rc_multipage.pdf").read_bytes()
        self.assertEqual(inspect_drawing(data, 2)["page"], 2)
        with self.assertRaises(ValueError):
            inspect_drawing(data, 21)
        with self.assertRaises(ValueError):
            inspect_drawing(drawing_bytes(ladder()), 2)
        with self.assertRaises(ValueError):
            inspect_drawing(b"")
        self.assertEqual(
            inspect_drawing(drawing_bytes(Image.new("L", (260, 120), 255)))["components"], []
        )
