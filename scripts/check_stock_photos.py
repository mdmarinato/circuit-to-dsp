"""Score local component crops without printing labels, filenames or OCR text.

Use a UTF-8 CSV with header path,mode,kind,value and one relative image path
per row. Leave both kind and value empty for a negative control. Keep the
CSV and photos together outside the checkout. Only aggregate counts are printed.
"""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from circuit2dsp.stock import identify_part, part_key


KINDS = {"bands": {"R"}, "smd": {"R"}, "chip": {"IC", "D"}, "capacitor": {"C"}}
OUTCOMES = ("correct", "wrong", "ambiguous", "abstained", "negative_false_positives", "true_negatives")


def score(root, row):
    path, mode, kind, value = (field.strip() for field in row)
    if mode not in KINDS or bool(kind) != bool(value) or (kind and kind.upper() not in KINDS[mode]):
        raise ValueError
    expected = part_key(kind, value) if kind else None
    relative = Path(path)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError
    photo = (root / relative).resolve(strict=True)
    if not photo.is_relative_to(root) or not photo.is_file() or photo.stat().st_size > 10 * 1024 * 1024:
        raise ValueError
    readings = identify_part(photo.read_bytes(), mode)
    # Two directions may give the same nominal value.
    keys = {part_key(item["kind"], item["value"]) for item in readings}
    if expected is None:
        return mode, "negative_false_positives" if keys else "true_negatives"
    if not keys:
        return mode, "abstained"
    if len(keys) > 1:
        return mode, "ambiguous"
    return mode, "correct" if expected in keys else "wrong"


def benchmark(manifest):
    total = Counter(dict.fromkeys(OUTCOMES, 0))
    by_mode = {}
    try:
        root = manifest.resolve(strict=True).parent
        with manifest.open(encoding="utf-8-sig", newline="") as stream:
            rows = csv.reader(stream, strict=True)
            if next(rows, None) != ["path", "mode", "kind", "value"]:
                raise ValueError("Expected CSV header path,mode,kind,value.")
            for row in rows:
                if not row:
                    continue
                try:
                    mode, outcome = score(root, row)
                except (ValueError, OSError, RuntimeError):
                    raise ValueError(f"Line {rows.line_num}: check labels, local image and OCR setup.") from None
                if mode not in by_mode:
                    by_mode[mode] = Counter(dict.fromkeys(OUTCOMES, 0))
                by_mode[mode][outcome] += 1
                total[outcome] += 1
    except (OSError, UnicodeError, csv.Error, RuntimeError):
        raise ValueError("Cannot read the local UTF-8 CSV.") from None
    if not by_mode:
        raise ValueError("Provide at least one labeled image or negative control.")
    return {"total": total, "by_mode": by_mode}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(benchmark(args.manifest), indent=2))
    except ValueError as error:
        parser.error(str(error))
