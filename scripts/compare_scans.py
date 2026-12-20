"""Compare two independent-scans.json reports without re-running OCR."""

import argparse
import json
from pathlib import Path


def index(report):
    rows = {}
    for group, suite in (("primary", report), ("additional", report["held_out"])):
        if not suite["cases"]:
            raise ValueError(f"Empty {group} suite")
        for case in suite["cases"]:
            key = (
                group,
                case["case"],
                case["dpi"],
                case["contrast"],
                case["rotation_degrees"],
            )
            if key in rows:
                raise ValueError(f"Duplicate case {key}")
            rows[key] = case
    return rows


def outcome(row, reviewed=False):
    prefix = "reviewed_" if reviewed else ""
    if row[prefix + "false_acceptance"]:
        return "unsafe"
    if row["negative_control"]:
        return "blocked" if row[prefix + "negative_control_blocked"] else "unsafe"
    return "exact" if row[prefix + "correct_export"] else "review"


def compare(before, after):
    old, new = index(before), index(after)
    if old.keys() != new.keys():
        raise ValueError(f"Different case sets: {sorted(old.keys() ^ new.keys())}")
    identity = (
        "source_sha256",
        "raster_pdf_sha256",
        "expected_values",
        "expected_pins",
        "selection",
        "negative_control",
    )
    lines, failures = [], []
    for name in ("tesseract", "rapidocr_enabled"):
        if before[name] != after[name]:
            lines.append(f"Environment change: {name} {before[name]} -> {after[name]}")
    for group in ("primary", "additional"):
        keys = [k for k in sorted(new) if k[0] == group]
        for k in keys:
            for field in identity:
                if old[k][field] != new[k][field]:
                    raise ValueError(f"Changed {field} for {k}")
        for reviewed in (False, True):
            label = "reviewed" if reviewed else "OCR"
            previous = [outcome(old[k], reviewed) for k in keys]
            current = [outcome(new[k], reviewed) for k in keys]
            controls = sum(new[k]["negative_control"] for k in keys)
            lines.append(
                f"{group} {label}: exact {previous.count('exact')} -> "
                f"{current.count('exact')}/{len(keys) - controls}, "
                f"controls blocked {current.count('blocked')}/{controls}, "
                f"unsafe {current.count('unsafe')}"
            )
            for k, a, b in zip(keys, previous, current):
                if a != b:
                    lines.append(
                        f"  {k[1]} at {k[2]} DPI ({k[3]} contrast, {k[4]} deg): {a} -> {b}"
                    )
                if b == "unsafe" or (b == "review" and (a == "exact" or reviewed)):
                    failures.append((k, label))
    return lines, failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        lines, failures = compare(
            *(json.loads(p.read_text()) for p in (args.before, args.after))
        )
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(f"Cannot compare reports: {exc}")
    print(*lines, sep="\n")
    for k, label in failures:
        print(f"Check {k} ({label})")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
