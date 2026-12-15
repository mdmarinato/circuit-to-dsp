"""Measure Studio RC proposals under individual and combined scan degradations."""

import argparse
import hashlib
import json
from math import cos, radians, sin
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageEnhance

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from circuit2dsp.converter import ROOT, analyze
from scripts.review_raster_rc import propose_scan, review, review_image


FIXTURES = ROOT / "fixtures/raster"
CASES = (
    ("low_pass", "rc_mono_no_popups", {"C1": ["out", "0"], "R1": ["in", "out"]}),
    ("high_pass", "high_pass", {"C1": ["in", "out"], "R1": ["out", "0"]}),
    ("high_pass_open", None, {"C1": ["in", "out"], "R1": ["out", None]}),
)
CONDITIONS = (
    ("baseline", 144, 1.0, 0),
    ("96-dpi-at-70-percent", 96, 0.7, 0),
    ("72-dpi-at-55-percent", 72, 0.55, 0),
    ("96-dpi", 96, 1.0, 0),
    ("72-dpi", 72, 1.0, 0),
    ("85-percent-contrast", 144, 0.85, 0),
    ("55-percent-contrast", 144, 0.55, 0),
    ("70-percent-contrast", 144, 0.7, 0),
    ("40-percent-contrast", 144, 0.4, 0),
    ("minus-one-degree", 144, 1.0, -1),
    ("plus-one-degree", 144, 1.0, 1),
)
VALUES = {"C1": "100n", "R1": "10k"}


def prepare_scan(path, image, selection, dpi, contrast, angle):
    if contrast != 1:
        image = ImageEnhance.Contrast(image).enhance(contrast)
    left, top, right, bottom = selection["symbol_region"]
    center = ((left + right) / 2, (top + bottom) / 2)
    if angle:
        image = image.rotate(angle, Image.Resampling.BICUBIC, center=center, fillcolor=255)
    if dpi != 144:
        image = image.resize(tuple(round(size * dpi / 144) for size in image.size),
                             Image.Resampling.LANCZOS)
    image.save(path, resolution=dpi, creationDate=None, modDate=None)
    annotation = {**selection, "pdf_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    if angle:
        # Use the same rotation as the image, with coordinates increasing downward.
        c, s = cos(radians(angle)), sin(radians(angle))
        x0, y0 = center
        annotation["net_anchors"] = {
            net: [round(x0 + c * (x - x0) + s * (y - y0)),
                  round(y0 - s * (x - x0) + c * (y - y0))]
            for net, (x, y) in selection["net_anchors"].items()
        }
    return annotation


def measure(path, annotation, expected_pins, expected_vult, expected_values=VALUES, *, verify_reviewed=False):
    report = propose_scan(path, annotation)
    components = report.get("components", [])
    observations = {}
    for part in components:
        reference = part["kind"] + "1"
        pin_candidates = [sorted({route["net"] for route in pin["candidate_paths"]})
                          for pin in part["pins"]]
        observations[reference] = {
            "fields": part["fields"],
            "pin_candidates": pin_candidates,
            "pin_gap_samples": [pin["gap_samples"] for pin in part["pins"]],
            "expected_pin_candidates": [
                [net] if net is not None else [] for net in expected_pins[reference]
            ],
        }
    # Count unresolved and incorrect candidates independently of final draft coverage.
    field_results = {"correct": 0, "incorrect": 0, "unresolved": 0}
    pin_matches = 0
    for reference in expected_pins:
        observation = observations.get(reference, {})
        for field, expected in (("id", reference), ("value", expected_values[reference])):
            candidate = observation.get("fields", {}).get(field, {}).get("candidate")
            outcome = "unresolved" if candidate is None else "correct" if candidate == expected else "incorrect"
            field_results[outcome] += 1
        pin_matches += sum(actual == expected for actual, expected in zip(
            observation.get("pin_candidates", []), observation.get("expected_pin_candidates", [])))
    draft = report.get("draft_review")
    result = {
        "status": report["status"],
        "deskew": report.get("deskew"),
        "symbols": report.get("symbols", [
            {"kind": part["kind"], "box": part["box"]} for part in components
        ]),
        "observations": observations,
        "field_results": field_results,
        "pin_matches": pin_matches,
        "draft": draft is not None,
    }
    if draft is not None:
        parts = draft["components"]
        result["values_match"] = {part["id"]: part["value"] for part in parts} == expected_values
        result["pins_match"] = {
            part["id"][0] + "1": [pin["net"] for pin in part["pins"]] for part in parts
        } == expected_pins
        try:
            _, source = review(path, {**draft, "confirmed": True})
        except ValueError as error:
            result["review_error"] = str(error)
        else:
            result["vult_matches"] = source == expected_vult
    if verify_reviewed:
        result.update(measure_reviewed(path, report, expected_pins, expected_vult, expected_values))
    return result


def measure_reviewed(path, report, expected_pins, expected_vult, expected_values):
    """Simulate entering the known labels in Studio and confirming the proposed routes."""
    conflicts = report.get("anchor_conflicts", [])
    result = {"reviewed_accepted": False, "reviewed_correct_export": False, "anchor_conflicts": conflicts}
    components = report.get("components", [])
    if conflicts or sorted(part["kind"] for part in components) != ["C", "R"]:
        return result
    parts = []
    for part in components:
        pins = part["pins"]
        if len(pins) != 2 or any(pin["gap_samples"] or len(pin["candidate_paths"]) != 1 for pin in pins):
            return result
        reference = part["kind"] + "1"
        parts.append({"id": reference, "value": expected_values[reference],
                      "pins": [pin["candidate_paths"][0] for pin in pins]})
    packet = {key: report[key] for key in ("pdf_sha256", "deskew", "ink_mode") if key in report}
    try:
        _, source = review(path, {**packet, "confirmed": True, "components": parts})
    except ValueError as error:
        return {**result, "reviewed_error": str(error)}
    pins_match = {part["id"]: [pin["net"] for pin in part["pins"]] for part in parts} == expected_pins
    return {**result, "reviewed_accepted": True,
            "reviewed_correct_export": pins_match and source == expected_vult}


def run_benchmark():
    review_fixture = FIXTURES / "high_pass_scan_review.json"
    original = json.loads(review_fixture.read_text())
    selection = {key: original[key] for key in ("symbol_region", "net_anchors")}
    results = []
    with TemporaryDirectory() as temporary:
        derivative = Path(temporary) / "degraded.pdf"
        for case, reference, pins in CASES:
            source = FIXTURES / f"{case}_scan.pdf"
            baseline = {**selection, "pdf_sha256": hashlib.sha256(source.read_bytes()).hexdigest()}
            image = review_image(source, baseline)
            expected_vult = None
            if reference:
                expected_vult = analyze(ROOT / "fixtures/kicad" / f"{reference}.pdf")["source"]
            for name, dpi, contrast, angle in CONDITIONS:
                if name == "baseline":
                    scan, annotation = source, baseline
                else:
                    scan = derivative
                    annotation = prepare_scan(scan, image, selection, dpi, contrast, angle)
                result = measure(scan, annotation, pins, expected_vult)
                correct_draft = all(result.get(key) is True for key in
                                    ("values_match", "pins_match", "vult_matches"))
                requires_draft = reference is not None and (
                    name == "baseline" or name.endswith("-contrast")
                    or (case == "high_pass" and name in {"minus-one-degree", "plus-one-degree"})
                )
                regression = (result["draft"] or requires_draft) and not correct_draft
                results.append({
                    "case": case, "condition": name, "effective_dpi": dpi,
                    "contrast": contrast, "rotation_degrees": angle, "expected_pins": pins,
                    "expected_values": VALUES, "regression": regression, **result,
                })
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="Path for the JSON observations")
    args = parser.parse_args()
    results = run_benchmark()
    args.report.write_text(json.dumps(results, indent=2) + "\n")
    for result in results:
        outcome = result["status"]
        if result["regression"]:
            outcome = "regression"
        elif result["draft"]:
            outcome = "verified draft"
        print(f'{result["case"]:14} {result["condition"]:20} {outcome}')
    return int(any(result["regression"] for result in results))


if __name__ == "__main__":
    raise SystemExit(main())
