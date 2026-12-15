"""Measure recognition on separate RC layouts with annotated anchors and known netlists."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import os
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

import pdfplumber
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from circuit2dsp.converter import analyze_netlist
from scripts.check_degraded_scans import measure, prepare_scan
from test_vector_topology import vector_fixture

CASES = (
    ("kicad-rotated-labels", 220, 22, {}, False),
    ("straight-alternate", 220, 22, {}, False),
    ("ground-detour", 100, 33, {"routed_wire": "bent"}, False),
    ("sideways-capacitor", 150, 15, {"sideways_capacitor": True}, False),
    ("open-ground", 220, 22, {}, True),
    ("crossing-conflict", 100, 33, {"crossing": True, "dot": True}, True),
)
DPI = (144, 96, 72)


def value_errors(observations, values):
    errors = []
    for reference, observation in observations.items():
        candidate = observation["fields"]["value"]["candidate"]
        expected = values[reference]
        if candidate is None or candidate == expected:
            continue
        expected_number, expected_suffix = re.fullmatch(r"([0-9.]+)(.*)", expected).groups()
        number, suffix = re.fullmatch(r"([0-9.]+)(.*)", candidate).groups()
        errors.append({"reference": reference, "expected": expected, "candidate": candidate,
                       "digits": number != expected_number, "suffix": suffix != expected_suffix})
    return errors


def summarize(cases):
    positives = [case for case in cases if not case["negative_control"]]
    negatives = [case for case in cases if case["negative_control"]]
    return {
        "positive_cases": len(positives),
        "correct_exports": sum(case["correct_export"] for case in positives),
        "negative_cases": len(negatives),
        "negative_controls_blocked": sum(case["negative_control_blocked"] for case in negatives),
        "false_acceptances": sum(case["false_acceptance"] for case in cases),
        "reviewed_correct_exports": sum(case["reviewed_correct_export"] for case in cases),
        "reviewed_negative_controls_blocked": sum(
            case["reviewed_negative_control_blocked"] for case in negatives),
        "reviewed_false_acceptances": sum(case["reviewed_false_acceptance"] for case in cases),
        "positive_fields": {
            outcome: sum(case["field_results"][outcome] for case in positives)
            for outcome in ("correct", "incorrect", "unresolved")
        },
    }


def measure_case(scan, annotation, name, dpi, provenance, source_hash, pins, values, *,
                 blocked=False, contrast=1, angle=0):
    expected = (None if blocked else analyze_netlist(
        (".netlist\n" + "".join(f"{ref} {' '.join(nodes)} {values[ref]}\n"
                                 for ref, nodes in pins.items()) + ".end\n").encode())["source"])
    try:
        measured = measure(scan, annotation, pins, expected, values, verify_reviewed=True)
    except ValueError as error:
        measured = {"status": "rejected", "reason": str(error),
                    "field_results": {"correct": 0, "incorrect": 0, "unresolved": 4}}
    exported = "vult_matches" in measured
    exact = all(measured.get(key) is True for key in ("values_match", "pins_match", "vult_matches"))
    reviewed_exported = measured.get("reviewed_accepted", False)
    reviewed_exact = measured.get("reviewed_correct_export", False)
    return {
        "case": name, "dpi": dpi, "contrast": contrast, "rotation_degrees": angle,
        "negative_control": blocked, "source": provenance, "source_sha256": source_hash,
        "raster_pdf_sha256": annotation["pdf_sha256"],
        "expected_values": values, "expected_pins": pins,
        "selection": {key: annotation[key] for key in ("symbol_region", "net_anchors")},
        "accepted": exported, "correct_export": not blocked and exact,
        "false_acceptance": exported and (blocked or not exact),
        "negative_control_blocked": not exported if blocked else None,
        "reviewed_false_acceptance": reviewed_exported and (blocked or not reviewed_exact),
        "reviewed_negative_control_blocked": not reviewed_exported if blocked else None,
        "value_errors": value_errors(measured.get("observations", {}), values),
        **measured,
    }


def run(directory):
    results = []
    for name, capacitance, resistance, options, blocked in CASES:
        values = {"C1": f"{capacitance}n", "R1": f"{resistance}k"}
        if name == "kicad-rotated-labels":
            provenance = "fixtures/kicad/rc_rotated_fields.pdf"
            vector = (ROOT / provenance).read_bytes()
            selection = {"symbol_region": [640, 430, 920, 620],
                         "net_anchors": {"in": [691, 490], "out": [878, 490], "0": [821, 590]}}
        else:
            provenance = "tests/test_vector_topology.py::vector_fixture"
            scale = 0.45
            vector = vector_fixture(scale=scale, **options)
            vector = vector.replace(b"(10k)", f"({values['R1']})".encode())
            vector = vector.replace(b"(100n)", f"({values['C1']})".encode())
            if name == "open-ground":
                vector = vector.replace(b"190 91 m 190 52 l", b"190 81 m 190 52 l")
            ground_x = 239 if options.get("sideways_capacitor") else 190
            # Sample the ground wire just above its endpoint at every DPI, including the controls.
            selection = {"symbol_region": [round(point * scale) for point in (100, 71, 488, 265)],
                         "net_anchors": {key: [round(point * scale) for point in pair] for key, pair in
                                         {"in": [100, 142], "out": [468, 142],
                                          "0": [ground_x * 2, 312]}.items()}}
        with pdfplumber.open(BytesIO(vector)) as document:
            image = document.pages[0].to_image(resolution=144, antialias=True).original.convert("L")
        pins = {"R1": ["in", "out"], "C1": ["out", None if name == "open-ground" else "0"]}
        for dpi in DPI:
            scan = directory / f"{name}-{dpi}.pdf"
            annotation = prepare_scan(scan, image, selection, dpi, 1, 0)
            results.append(measure_case(scan, annotation, name, dpi, provenance, sha256(vector).hexdigest(),
                                        pins, values, blocked=blocked))
    return results


def draw_label(image, position, text, font, angle=0):
    left, top, right, bottom = font.getbbox(text)
    label = Image.new("L", (right - left + 4, bottom - top + 4), 255)
    ImageDraw.Draw(label).text((2 - left, 2 - top), text, font=font, fill=0)
    image.paste(label.rotate(angle, expand=True, fillcolor=255), position)


def held_out_layouts(*, rotated=("6.8k", "150n"), compact=("39k", "0.22u")):
    """Draw additional layouts before degradation, with connectivity specified independently."""
    low_pass = Image.new("L", (500, 320), 255)
    draw = ImageDraw.Draw(low_pass)
    draw.rectangle((135, 100, 167, 112), outline=0, width=2)
    for path in (((72, 106), (135, 106)), ((167, 106), (410, 106)), ((305, 106), (305, 172)),
                 ((292, 172), (318, 172)), ((292, 181), (318, 181)), ((305, 181), (305, 267))):
        draw.line(path, fill=0, width=2)
    font = ImageFont.load_default(size=15)
    for position, label, angle in (((125, 65), "R1", 90), ((153, 55), rotated[0], 90),
                                   ((325, 154), "C1", 0), ((325, 174), rotated[1], 0)):
        draw_label(low_pass, position, label, font, angle)
    yield ("rotated-resistor", low_pass,
           {"symbol_region": [70, 49, 415, 271], "net_anchors": {"in": [78, 106], "out": [403, 106], "0": [305, 256]}},
           {"R1": ["in", "out"], "C1": ["out", "0"]}, {"R1": rotated[0], "C1": rotated[1]}, False)

    high_pass = Image.new("L", (500, 320), 255)
    draw = ImageDraw.Draw(high_pass)
    draw.rectangle((324, 174, 336, 206), outline=0, width=2)
    for path in (((72, 106), (150, 106)), ((150, 94), (150, 118)), ((159, 94), (159, 118)),
                 ((159, 106), (420, 106)), ((330, 106), (330, 174)), ((330, 206), (330, 265))):
        draw.line(path, fill=0, width=2)
    font = ImageFont.load_default(size=16)
    for position, label in (((112, 70), "C1"), ((150, 70), compact[1]),
                            ((345, 173), "R1"), ((345, 194), compact[0])):
        draw_label(high_pass, position, label, font)
    selection = {"symbol_region": [70, 65, 425, 270],
                 "net_anchors": {"in": [78, 106], "out": [414, 106], "0": [330, 255]}}
    values = {"C1": compact[1], "R1": compact[0]}
    yield "compact-high-pass", high_pass, selection, {"C1": ["in", "out"], "R1": ["out", "0"]}, values, False
    opened = high_pass.copy()
    ImageDraw.Draw(opened).rectangle((324, 225, 336, 234), fill=255)
    yield "compact-open-ground", opened, selection, {"C1": ["in", "out"], "R1": ["out", None]}, values, True


def run_held_out(directory):
    cases = []
    for name, image, selection, pins, values, blocked in held_out_layouts():
        for dpi, contrast, angle in ((96, 0.8, 0), (72, 0.65, 0.7)):
            scan = directory / f"{name}-{dpi}.pdf"
            annotation = prepare_scan(scan, image, selection, dpi, contrast, angle)
            cases.append(measure_case(scan, annotation, name, dpi, "held_out_layouts",
                                      sha256(image.tobytes()).hexdigest(), pins, values,
                                      blocked=blocked, contrast=contrast, angle=angle))
    return cases


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "build/independent-scans.json")
    args = parser.parse_args()
    with TemporaryDirectory() as temporary:
        cases = run(Path(temporary))
        held_out = run_held_out(Path(temporary))
    report = {
        "scope": "KiCad and authored vector RC layouts with operator-provided anchors, rasterized in the lab.",
        "cases": cases,
        "summary": summarize(cases),
        "by_dpi": {dpi: summarize([case for case in cases if case["dpi"] == dpi]) for dpi in DPI},
        "held_out": {
            "cases": held_out,
            "summary": summarize(held_out),
            "by_dpi": {dpi: summarize([case for case in held_out if case["dpi"] == dpi]) for dpi in (96, 72)},
        },
        "rapidocr_enabled": os.environ.get("CIRCUIT_RAPIDOCR") == "1",
        "tesseract": subprocess.check_output(["tesseract", "--version"], text=True).splitlines()[0],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report["summary"]))
    print("Additional layouts", json.dumps(report["held_out"]["summary"]))
    raise SystemExit(int(any(
        case["false_acceptance"] or case["reviewed_false_acceptance"]
        or (not case["negative_control"] and not case["reviewed_correct_export"])
        for case in cases + held_out
    )))
