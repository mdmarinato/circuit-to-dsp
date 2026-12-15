"""Reconstruct a reviewed DC network from a Studio inspection. Never run uploaded code."""

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.inspection import inspect_drawing


def template(report):
    choices = {}
    for item in report["components"]:
        record = {"kind": item["kind"], "pins": item.get("pins", []), "name": "", "value": None}
        if item["kind"] == "source candidate":
            record["first"] = None
        for field in ("polarity_hint", "value_hint"):
            if field in item:
                record[field] = item[field]
        choices[str(item["index"])] = record
    return {"sha256": report["sha256"], "page": report["page"], "ground": None, "parts": choices}


def reconstruct(report, review, *, ac=False):
    """Use only observed wire groups. A review supplies device identity, polarity and value."""
    if report["sha256"] != review.get("sha256") or report["page"] != review.get("page"):
        raise ValueError("Review the same file and page.")
    if report["possible_gaps"]:
        raise ValueError("Resolve the possible wire gaps first.")
    items = report["components"]
    choices = review["parts"]
    if not 2 <= len(items) <= 100 or set(choices) != {str(p["index"]) for p in items}:
        raise ValueError("Review every component on a page with 2 to 100 devices.")
    wires = {w["net"] for w in report["wires"]}
    ground = review["ground"]
    if ground not in wires:
        raise ValueError("Select a visible ground wire.")
    rows = []
    counts = Counter()
    adjacent = defaultdict(set)
    used = set()
    voltage_groups = {node: node for node in wires}
    prefix = "[RLCV]" if ac else "[RVI]"
    for item in items:
        choice = choices[str(item["index"])]
        if choice["kind"] != item["kind"] or choice["pins"] != item.get("pins", []):
            raise ValueError("Pin evidence changed. Generate a new review.")
        name = choice["name"]
        if not re.fullmatch(prefix + "[1-9][0-9]{0,3}", name) or name in used:
            raise ValueError("Choose a unique supported device name with a positive number.")
        used.add(name)
        expected = {"R": "resistor", "L": "inductor", "C": "capacitor"}.get(name[0], "source candidate")
        if item["kind"] != expected or len(item.get("pins", [])) != 2:
            raise ValueError(f"Check the two terminals and symbol for {name}.")
        value = choice["value"]
        if type(value) not in (float, int) or not 1e-12 <= value <= 1e12:
            raise ValueError("Supply positive finite SI values.")
        a, b = [pin["net"] for pin in item["pins"]]
        if a == b or a not in wires or b not in wires:
            raise ValueError(f"Open or shorted terminals at {name}.")
        if expected == "source candidate":
            if choice.get("first") not in (a, b):
                raise ValueError(f"Specify the positive terminal or current origin for {name}.")
            if choice["first"] == b:
                a, b = b, a
        counts.update((a, b))
        if name.startswith("V"):
            left, right = voltage_groups[a], voltage_groups[b]
            if left == right:
                raise ValueError("A loop of ideal voltage sources has no unique current.")
            for node, group in voltage_groups.items():
                if group == right:
                    voltage_groups[node] = left
        if not name.startswith("I"):
            adjacent[a].add(b)
            adjacent[b].add(a)
        rows.append((name, a, b, value))
    if not any(name.startswith(("V", "I")) for name in used):
        raise ValueError("Review at least one independent source.")
    if min(counts.values()) < 2:
        raise ValueError("A terminal is dangling.")
    reached = set()
    todo = [ground]
    while todo:
        node = todo.pop()
        if node not in reached:
            reached.add(node)
            todo.extend(adjacent[node] - reached)
    if reached != set(counts):
        raise ValueError("A wire group lacks a path to ground.")
    mapping = {node: ("0" if node == ground else node) for node in counts}
    return [(name, mapping[a], mapping[b], value) for name, a, b, value in rows]


def deck(rows):
    return "\n".join(
        [
            "Reviewed DC network",
            *(f"{name} {a} {b} {value:.12g}" for name, a, b, value in rows),
            ".op",
            ".end",
            "",
        ]
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drawing", type=Path)
    parser.add_argument("review", type=Path, nargs="?", help="Omit to print a blank review.")
    parser.add_argument("--page", type=int, default=1, help="Page number for a blank review")
    args = parser.parse_args()
    try:
        data = args.drawing.read_bytes()
        if args.review is None:
            print(json.dumps(template(inspect_drawing(data, args.page)), indent=2))
        else:
            review = json.loads(args.review.read_text())
            report = inspect_drawing(data, review["page"])
            print(deck(reconstruct(report, review)), end="")
    except (KeyError, TypeError, ValueError, OSError, AttributeError) as exc:
        parser.error(str(exc))
