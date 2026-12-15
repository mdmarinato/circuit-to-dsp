"""Verify the wire groups in six pinned CircuitVision photographs against DC references."""

import argparse
import json
import subprocess
import sys
from collections import defaultdict
from io import BytesIO
from math import cos, hypot, radians, sin
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.spice_runtime import load_spice
from circuit2dsp.inspection import inspect_drawing
from circuit2dsp.inspection_labels import center
from scripts.check_external_drawings import DRAWINGS
from scripts.review_dc import deck, reconstruct, template

# Manual transcription from the photographs. Positions identify the parts for
# this bench only. A source lists the top or left node first, then the other
# node. A negative value reverses that orientation. Probe values follow KCL.
CASES = {
    "dc-series-parallel": (
        [
            ("V1", 0.22, 0.46, "a", "0", 12),
            ("R1", 0.43, 0.25, "a", "x", 4),
            ("R2", 0.58, 0.44, "x", "0", 6),
            ("R3", 0.74, 0.41, "x", "0", 12),
        ],
        {"x": 6},
    ),
    "dc-superposition": (
        [
            ("V1", 0.2, 0.54, "a", "0", 12),
            ("V2", 0.79, 0.52, "b", "0", 6),
            ("R1", 0.35, 0.27, "a", "x", 4),
            ("R2", 0.5, 0.53, "x", "0", 6),
            ("R3", 0.65, 0.25, "x", "b", 2),
        ],
        {"x": 72 / 11},
    ),
    "dc-flipped-source": (
        [
            ("V1", 0.17, 0.54, "a", "0", -10),
            ("R1", 0.32, 0.27, "a", "x", 2000),
            ("R2", 0.5, 0.54, "x", "0", 3000),
            ("I1", 0.8, 0.53, "x", "0", -0.004),
        ],
        {"x": -1.2},
    ),
    "dc-sideways-source": (
        [
            ("V1", 0.19, 0.57, "a", "0", 12),
            ("V2", 0.66, 0.29, "x", "b", -6),
            ("R1", 0.34, 0.29, "a", "x", 4),
            ("R2", 0.5, 0.56, "x", "0", 6),
            ("R3", 0.81, 0.56, "b", "0", 3),
        ],
        {"x": 4 / 3, "b": 22 / 3},
    ),
    "hand-drawn-dc": (
        [
            ("V1", 0.22, 0.58, "a", "0", 5),
            ("I1", 0.73, 0.53, "x", "0", 2),
            ("R1", 0.37, 0.32, "a", "x", 3),
            ("R2", 0.54, 0.52, "x", "0", 10),
        ],
        {"x": -10 / 13},
    ),
    "dc-wheatstone": (
        [
            ("V1", 0.19, 0.52, "a", "0", 10),
            ("R1", 0.48, 0.34, "a", "x", 100),
            ("R2", 0.69, 0.34, "a", "y", 200),
            ("R3", 0.48, 0.69, "x", "0", 300),
            ("R4", 0.69, 0.69, "y", "0", 400),
            ("R5", 0.59, 0.52, "x", "y", 50),
        ],
        {"x": 225 / 31, "y": 220 / 31},
    ),
}


def bind_parts(report, reference):
    """Bind values by location and compare pin incidence up to wire renaming."""
    _, _, width, height = report["bounds"]
    expected = defaultdict(set)
    observed = defaultdict(set)
    review = template(report)
    choices = {}
    for name, x, y, a, b, value in reference:
        expected[a].add(name)
        expected[b].add(name)
        matches = []
        for item in report["components"]:
            u, v = center(item["box"])
            if hypot(u / width - x, v / height - y) < 0.075:
                matches.append(item)
        if len(matches) != 1:
            raise ValueError(f"Expected one candidate near {name}.")
        item = matches[0]
        key = str(item["index"])
        if key in choices:
            raise ValueError("Two parts matched the same symbol.")
        choice = {"name": name, "value": abs(value)}
        pins = item.get("pins", [])
        if len(pins) != 2 or any(not p["net"] for p in pins):
            raise ValueError(f"Missing terminal for {name}.")
        if name.startswith(("L", "C")):
            choice.update(value=None, reactance_ohm=value)
        if name.startswith(("V", "I")):
            (x1, y1), (x2, y2) = [p["point"] for p in pins]
            axis = 0 if abs(x1 - x2) > abs(y1 - y2) else 1
            first, second = sorted(pins, key=lambda p: p["point"][axis])
            choice["first"] = (first if value > 0 else second)["net"]
        for p in pins:
            observed[p["net"]].add(name)
        choices[key] = choice
        review["parts"][key].update(choice)
    mapping = {}
    for node, devices in expected.items():
        matches = [net for net, connected in observed.items() if connected == devices]
        if len(matches) != 1:
            raise ValueError(f"Connection mismatch at {node}.")
        mapping[node] = matches[0]
    if len(set(mapping.values())) != len(observed) or len(expected) != len(observed):
        raise ValueError("Wire groups differ from the reference.")
    review["ground"] = mapping["0"]
    return review, mapping


def compare(report, reference):
    review, mapping = bind_parts(report, reference)
    return reconstruct(report, review), mapping, review


def score_hints(review):
    """Count suggestions against the manual review without feeding them into the deck."""
    scores = {key: {"correct": 0, "incorrect": 0, "unresolved": 0} for key in ("value", "polarity")}
    for part in review["parts"].values():
        hint = part.get("value_hint")
        units = {"R": ("k", "K", "Ω"), "V": "V", "I": "A"}
        matches = (
            hint
            and hint["text"].endswith(units[part["name"][0]])
            and abs(hint["value_si"] - part["value"]) <= 1e-9 * part["value"]
        )
        scores["value"]["unresolved" if not hint else "correct" if matches else "incorrect"] += 1
        if "first" in part:
            hint = part.get("polarity_hint")
            mark = "positive" if part["name"].startswith("V") else "arrow tail"
            matches = hint and hint["first"] == part["first"] and hint["mark"] == mark
            scores["polarity"]["unresolved" if not hint else "correct" if matches else "incorrect"] += 1
    return scores


def simulate(spice, rows, probes):
    def command(text):
        if spice.ngSpice_Command(text.encode()):
            raise RuntimeError(f"ngspice failed on {text}")

    with TemporaryDirectory() as folder:
        source = Path(folder) / "network.cir"
        result = Path(folder) / "voltage.txt"
        source.write_text(deck(rows))
        command(f"source {source}")
        command("op")
        voltages = {}
        for label, node in probes.items():
            result.unlink(missing_ok=True)
            command(f"wrdata {result} v({node})")
            voltages[label] = float(result.read_text().split()[-1])
        command("destroy all")
    return voltages


def angle_checks(spice, data, reference, expected, angles):
    """Measure full recognition and connectivity after in-plane rotations."""
    photo = Image.open(BytesIO(data)).convert("RGB")
    photo.thumbnail((1200, 1200), Image.Resampling.LANCZOS)
    fill = tuple(map(int, np.median(np.asarray(photo)[::8, ::8], axis=(0, 1))))
    for angle in angles:
        rotated = photo.rotate(angle, Image.Resampling.BICUBIC, expand=True, fillcolor=fill)
        buffer = BytesIO()
        rotated.save(buffer, format="PNG")
        # Move only the bench's reference coordinates into the new frame.
        a = radians(angle)
        transformed = []
        for name, x, y, start, end, value in reference:
            dx, dy = (x - 0.5) * photo.width, (y - 0.5) * photo.height
            u = 0.5 + (dx * cos(a) + dy * sin(a)) / rotated.width
            v = 0.5 + (-dx * sin(a) + dy * cos(a)) / rotated.height
            transformed.append((name, u, v, start, end, value))
        yield {"angle": angle, **check_view(spice, buffer.getvalue(), transformed, expected)}


def check_view(spice, data, reference, expected):
    try:
        report = inspect_drawing(data)
        if report["status"] != "needs_review":
            raise RuntimeError("Inspection must leave conversion pending.")
        rows, mapping, review = compare(report, reference)
    except ValueError as exc:
        return {"passed": False, "reason": str(exc)}
    values = simulate(spice, rows, {k: mapping[k] for k in expected})
    error = max(abs(values[k] - v) for k, v in expected.items())
    return {"passed": error <= 1e-6, "max_error_volts": error, "hints": score_hints(review)}


def perspective_checks(spice, data, reference, expected):
    """Compress one edge of the page. Only the benchmark sees the homography."""
    import cv2

    photo = Image.open(BytesIO(data)).convert("RGB")
    photo.thumbnail((1200, 1200), Image.Resampling.LANCZOS)
    rgb = np.asarray(photo)
    fill = tuple(map(int, np.median(rgb[::8, ::8], axis=(0, 1))))
    w, h = photo.size
    corners = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    for inset in (0.05, 0.10):
        for edge in range(4):
            target = corners.copy()
            a, b = edge, (edge + 1) % 4
            shift = inset * (corners[b] - corners[a])
            target[a] += shift
            target[b] -= shift
            transform = cv2.getPerspectiveTransform(corners, target)
            projected = cv2.warpPerspective(rgb, transform, (w, h), borderValue=fill)
            buffer = BytesIO()
            Image.fromarray(projected).save(buffer, format="PNG")
            moved = []
            for name, x, y, start, end, value in reference:
                u, v, z = transform @ [x * w, y * h, 1]
                moved.append((name, u / z / w, v / z / h, start, end, value))
            yield {
                "edge": ("top", "right", "bottom", "left")[edge],
                "inset": inset,
                **check_view(spice, buffer.getvalue(), moved, expected),
            }


def check_ac(repo):
    """Three-mesh transcription. Reactances refer to an assumed 1 kHz stimulus."""
    from scripts.review_ac import validate

    # Coordinates and node incidence come from the visible wires, not the detector.
    reference = [
        ("V1", 0.317, 0.547, "in", "0", 50),
        ("R1", 0.296, 0.361, "in", "a", 50),
        ("R2", 0.249, 0.683, "0", "b", 40),
        ("C1", 0.149, 0.432, "a", "b", -40),
        ("C2", 0.449, 0.654, "0", "out", -50),
        ("L1", 0.379, 0.192, "a", "out", 50),
        ("L2", 0.365, 0.870, "b", "out", 75),
    ]
    report = inspect_drawing((repo / "examples/ac-three-mesh.jpg").read_bytes())
    review, mapping = bind_parts(report, reference)
    review.update(confirmed=True, frequency_hz=1000, phase_deg=-45, output=mapping["out"])
    evidence, _ = validate(report, review)
    # Repeat conversion with each other junction selected as the exported output.
    outputs = {"out": evidence}
    for junction in ("a", "b"):
        wire = mapping[junction]
        result, _ = validate(report, {**review, "output": wire})
        if not np.allclose(
            result["output_volts"], evidence["probes"][wire]["volts"], atol=1e-8, rtol=1e-6
        ):
            raise ValueError("Changing the output altered the measured junction voltage.")
        outputs[junction] = result
    # The series drawing has a visible interruption to the left of the coil.
    broken = inspect_drawing((repo / "examples/ac-rlc-phasor.jpg").read_bytes())
    if not any(
        item["kind"] == "inductor" and any(pin["net"] is None for pin in item["pins"])
        for item in broken["components"]
    ):
        raise ValueError("The unconnected inductor lead needs review.")
    return {
        "three_mesh": evidence,
        "review": review,
        "exports": {
            junction: {k: result[k] for k in ("output_net", "output_volts", "max_vult_error")}
            for junction, result in outputs.items()
        },
        "series_coil_unresolved": True,
    }


def check(directory, rotations=False, ac=False, extra_rotations=False, perspective=False):
    repo = directory / "CircuitVision"
    if (
        subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
        != DRAWINGS["CircuitVision"][0]
    ):
        raise ValueError("Use the pinned CircuitVision revision.")
    spice = load_spice()
    spice.ngSpice_Init(*([None] * 7))
    results = {}
    for title, (reference, expected) in CASES.items():
        data = (repo / "examples" / (title + ".jpg")).read_bytes()
        report = inspect_drawing(data)
        rows, mapping, review = compare(report, reference)
        actual = simulate(spice, rows, {key: mapping[key] for key in expected})
        if any(not abs(actual[k] - v) <= 1e-6 for k, v in expected.items()):
            raise ValueError(f"DC mismatch for {title}: {actual}")
        results[title] = {
            "review": review,
            "hints": score_hints(review),
            "deck": deck(rows),
            "probes": {k: mapping[k] for k in expected},
            "ngspice_volts": actual,
            "reference_volts": expected,
        }
        if rotations:
            results[title]["rotations"] = list(
                angle_checks(spice, data, reference, expected, (-7, 7, -15, 15))
            )
        if perspective:
            results[title]["perspective"] = list(perspective_checks(spice, data, reference, expected))
        if extra_rotations:
            results[title]["extra_rotations"] = list(
                angle_checks(spice, data, reference, expected, (-5, 5, -11, 11, -19, 19))
            )
    if ac:
        results["ac"] = check_ac(repo)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Folder containing the pinned CircuitVision clone")
    parser.add_argument("--rotations", action="store_true", help="Also measure 24 rotated photographs.")
    parser.add_argument(
        "--extra-rotations", action="store_true", help="Measure 36 more views at ±5°, ±11° and ±19°."
    )
    parser.add_argument(
        "--ac", action="store_true", help="Check the three-mesh RLC drawing and open coil."
    )
    parser.add_argument(
        "--perspective", action="store_true", help="Measure 48 views with one shortened page edge."
    )
    args = parser.parse_args()
    results = check(args.directory, args.rotations, args.ac, args.extra_rotations, args.perspective)
    print(json.dumps(results, indent=2, allow_nan=False))
