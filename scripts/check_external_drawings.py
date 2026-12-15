"""Measure exact public sources and independent drawings without running third-party code."""

import argparse
from hashlib import sha256
from collections import Counter
from math import hypot
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.board_reference import identify
from circuit2dsp.circuit_catalog import load_record
from circuit2dsp.converter import analyze_netlist
from circuit2dsp.inspection_raster import raster_report
from circuit2dsp.inspection_labels import center
from scripts.passive_scan import geometry, prepare
from scripts.review_raster_rc import normalize_scan

CIRCUITJS = "https://raw.githubusercontent.com/sharpie7/circuitjs1/dd47cf43a1baa91e2d6ae0f5884ccf0f589989bf/src/com/lushprojects/circuitjs1/public/circuits/"
FILTERS = {
    "filt-lopass": (
        "d0597daff90663b253606c961c7643cf365066224be264c67a7c4483aef49922",
        "R1 in out 187\nC1 out 0 0.00001",
    ),
    "filt-hipass": (
        "e63f62005245a8d1b1b1c812f8116c2ef5c66cbc947e8827881593b85d84701a",
        "C1 in out 0.00001\nR1 out 0 35",
    ),
    "bandpass": (
        "f5a870809657ba210b28906d852a7655734b1817f45cb7f68e073c22b00f30e8",
        "L1 out 0 0.5\nC1 out 0 31.7u\nR1 in out 250",
    ),
}
# Only read sample images. No external weights, notebooks or executable files.
DRAWINGS = {
    "CircuitSchematicImageInterpreter": (
        "343bc821ad9831c26d12597dd62dfa5ce5101620",
        "Test Images/*.tif",
    ),
    "CircuitNet": ("7cbc99b976ccdfa9dccc9ad001a74acaaa5b35cb", "dataset/circuits/*.jpg"),
    "CircuitVision": ("25bfaee5b7c49189ca3ee20654f0e4786e675f6c", "examples/*.jpg"),
    "Hand-Drawn-Circuit-Diagram-Recognition": (
        "5e5a957f41bdb60f4835fb7c887452a6dc469520",
        "data/inputs/*.jpg",
    ),
    "page2circuit": ("a523b7626ed97d51a6ecd47cd3b6a489b134d796", "readme_img/input.jpeg"),
}


OWNERS = {
    "CircuitSchematicImageInterpreter": "C-R-Kelly",
    "CircuitNet": "aaanthonyyy",
    "CircuitVision": "JKc66",
    "Hand-Drawn-Circuit-Diagram-Recognition": "wanghaoyu6661",
    "page2circuit": "gadhvirushiraj",
}


def prepare_clones(directory):
    directory.mkdir(parents=True, exist_ok=True)
    for project, (revision, _) in DRAWINGS.items():
        repo = directory / project
        if repo.exists():
            continue
        url = f"https://github.com/{OWNERS[project]}/{project}.git"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        subprocess.run(["git", "remote", "add", "origin", url], cwd=repo, check=True)
        subprocess.run(["git", "fetch", "--depth=1", "origin", revision], cwd=repo, check=True)
        subprocess.run(["git", "checkout", "-q", "--detach", revision], cwd=repo, check=True)


def photo_variants(path):
    with Image.open(path) as original:
        for width in (300, 400, 800):
            photo = original.convert("RGB").resize(
                (width, round(original.height * width / original.width))
            )
            frame = Image.new("RGB", (1366, 768), "white")
            frame.paste(photo, (480, 240))
            for image in (photo, frame):
                data = BytesIO()
                image.save(data, format="JPEG", quality=80)
                with Image.open(data) as jpeg:
                    match = identify(jpeg, data.getvalue())
                    if not match or match["match"] != "similar":
                        raise ValueError(f"Unexpected photo match at {width} pixels in {image.size}")


def fetch(directory, url, digest):
    path = directory / url.split("/")[-1]
    if not path.exists():
        body = subprocess.check_output(
            ["curl", "--max-time", "30", "--max-filesize", "10000000", "-fsSL", url]
        )
        if sha256(body).hexdigest() != digest:
            raise ValueError(f"Source changed: {url}")
        path.write_bytes(body)
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected local file: {path}")
    return path


def shape_evidence(path, image, annotations):
    """Measure geometry separately from graph acceptance and OCR."""
    image = image.convert("RGB")
    image.thumbnail((1200, 1200))
    report = raster_report(image, ocr=False)
    symbols = report["components"]
    connections = [p["net"] for s in symbols for p in s["pins"]]
    result = {
        "shapes": dict(Counter(s["kind"] for s in symbols)),
        "terminals": len(connections),
        "attached": sum(bool(net) for net in connections),
    }
    if annotations:
        # One-to-one class and point matches. The tolerance is 5% of image width.
        expected_counts = Counter(
            "source candidate" if item["class"].startswith(("current.", "voltage.")) else item["class"]
            for item in annotations
        )
        result["inventory_matches"] = result["shapes"] == dict(expected_counts)
        pairs = []
        for i, symbol in enumerate(symbols):
            x, y = center(symbol["box"])
            for j, truth in enumerate(annotations):
                expected = truth["class"]
                if expected.startswith(("current.", "voltage.")):
                    expected = "source candidate"
                if symbol["kind"] != expected:
                    continue
                a, b = truth["at"]
                distance = hypot(x - a * image.width, y - b * image.height)
                if distance <= 0.05 * image.width:
                    pairs.append((distance, i, j))
        seen = set()
        matched = set()
        for _, i, j in sorted(pairs):
            if i not in seen and j not in matched:
                seen.add(i)
                matched.add(j)
        result.update(
            expected=len(annotations), matched=len(matched), unmatched=len(symbols) - len(matched)
        )
    if path.suffix == ".tif":
        counts = {
            "test_image": {"resistor": 12},
            "test_image2": {"resistor": 2, "capacitor": 1, "cell": 1, "inductor": 4},
        }
        if result["shapes"] != counts[path.stem] or result["attached"] != len(connections):
            raise ValueError(f"Symbol or contact regression in {path.name}")
    return result


def evaluate(directory):
    cache = directory / "public"
    cache.mkdir(exist_ok=True)
    results = []
    for name, (digest, reference) in FILTERS.items():
        data = fetch(cache, CIRCUITJS + name + ".txt", digest).read_bytes()
        model = analyze_netlist(data)
        expected = analyze_netlist(reference.encode())

        def pins(graph):
            return [
                (c["id"], tuple(p["node"] for p in c["pins"]), round(c["value"], 14))
                for c in graph["components"]
            ]

        if pins(model["graph"]) != pins(expected["graph"]) or model["source"] != expected["source"]:
            raise ValueError(f"Connectivity, value or Vult mismatch for {name}")
        results.append({"file": name, "status": "matched", "reference": reference})
    record = load_record("cgs26")
    for role, info in record["images"].items():
        path = fetch(cache, info.get("url", record["source_asset"]), info["sha256"])
        with Image.open(path) as image:
            match = identify(image, path.read_bytes())
        if role == "board":
            photo_variants(path)
        if bool(match) != (role != "mixer"):
            raise ValueError(f"Unexpected CGS26 classification: {role}")
        results.append({"file": path.name, "status": "reference" if match else "review"})
    for project, (revision, pattern) in DRAWINGS.items():
        repo = directory / project
        if (
            subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
            != revision
        ):
            raise ValueError(f"Check the {project} revision.")
        files = sorted(repo.glob(pattern))
        if not files:
            raise ValueError(f"No input drawings in {project}.")
        annotations = (
            json.loads((repo / "examples/values.json").read_text()) if project == "CircuitVision" else {}
        )
        for path in files:
            with Image.open(path) as image:
                measured = shape_evidence(path, image, annotations.get(path.stem))
                image.thumbnail((1800, 1800))
                if identify(image, path.read_bytes()):
                    raise ValueError(f"Unrelated image matched CGS26: {path}")
                row = {
                    "file": str(path.relative_to(directory)),
                    "inspection": measured,
                    "sha256": sha256(path.read_bytes()).hexdigest(),
                }
                try:
                    trace = geometry(prepare(normalize_scan(image.convert("L")))[0])
                except ValueError as error:
                    row.update(status="abstained", reason=str(error))
                else:
                    row.update(status="inspect", ports=trace["net_anchors"])
                results.append(row)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Folder containing the five pinned clones")
    parser.add_argument(
        "--clone", action="store_true", help="Fetch missing repositories at pinned revisions"
    )
    args = parser.parse_args()
    if args.clone:
        prepare_clones(args.directory)
    print(json.dumps(evaluate(args.directory), indent=2))
