"""Characterize pinned Windfisch hardware sweeps without fitting a DSP model."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re

REVISION = "c305a21f717dfa2cc809e3488e7512d5c711304a"
FIRMWARE = "ef54a038da6c0d5c126d3517ab873899670ab93a"
ASSETS = {
    "bcm847": ("2019-05-25_bcm847.txt", "32504cc204df74abc263f9d48a9df1962dd7b06c1bacf0fa73f145f410d773ac", 1035),
    "hand_matched_bc547b": ("2019-05-25_pair1.txt", "6d99b947f0846e46ea7aee4501079f579d899acec6b2baf367256f1c04723ba9", 1032),
}
TRAIN = 512
ROW = re.compile(r"[ \t]*([0-9]+)[ \t]+([0-9]+)[ \t]+([0-9]+)[ \t]*")


def parse_legacy(raw):
    points, seen = [], set()
    for line_no, line in enumerate(raw.decode("ascii").splitlines(), 1):
        row = ROW.fullmatch(line)
        if not row:
            raise ValueError(f"Malformed legacy row {line_no}; no data repaired.")
        code, periods, ticks = map(int, row.groups())
        if not 0 <= code <= 4095 or code in seen or periods <= 0 or ticks <= 0:
            raise ValueError(f"Invalid or duplicate legacy row {line_no}.")
        seen.add(code)
        points.append((code * 0.0005, math.log2(10000 * periods / ticks)))
    return points


def line_fit(points):
    mean_x = math.fsum(x for x, _ in points) / len(points)
    mean_y = math.fsum(y for _, y in points) / len(points)
    slope = math.fsum((x - mean_x)*(y - mean_y) for x, y in points) / math.fsum(
        (x - mean_x)**2 for x, _ in points)
    return slope, mean_y - slope * mean_x


def compare(points):
    train, holdout = points[:TRAIN], points[TRAIN:]
    slope, offset = line_fit(train)
    held_slope, _ = line_fit(holdout)
    cent_errors = [1200 * (y - (slope * x + offset)) for x, y in holdout]
    rmse = math.sqrt(math.fsum(e**2 for e in cent_errors) / len(cent_errors))
    maximum = max(abs(e) for e in cent_errors)
    return {
        "fit_count": len(train), "holdout_count": len(holdout),
        "fit_octave_per_v": round(slope, 8), "holdout_octave_per_v": round(held_slope, 8),
        "holdout_rmse_cent": round(rmse, 6), "holdout_max_abs_cent": round(maximum, 6),
        "near_positive_1v_per_oct": .98 <= slope <= 1.02 and .98 <= held_slope <= 1.02,
    }


def characterize(source):
    result = {}
    for variant, (file, digest, count) in ASSETS.items():
        data = (source / file).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Unexpected SHA-256: {file}")
        points = parse_legacy(data)
        if len(points) != count:
            raise ValueError(f"Unexpected row count: {file}")
        original = compare(points)
        reversed_cv = compare([(-x, y) for x, y in points])
        if not original["near_positive_1v_per_oct"] or reversed_cv["near_positive_1v_per_oct"]:
            raise ValueError(f"Signed slope gate failed for {file}.")
        result[variant] = {
            "file": file, "sha256": digest, **original,
            "inverted_cv_holdout_octave_per_v": reversed_cv["holdout_octave_per_v"],
            "inverted_cv_pass": reversed_cv["near_positive_1v_per_oct"],
        }
    return {
        "scope": "External measured VCO sweeps only; no matched circuit simulation or DSP",
        "revision": REVISION, "acquisition_firmware": FIRMWARE,
        "supply": "Nominal 9 V battery; not logged or regulated",
        "nominal_v_per_dac_step": .0005, "time_tick_seconds": .0001,
        "fit": "OLS log2(f) versus nominal CV, first 512 rows in acquisition order",
        "holdout": "Remaining rows in acquisition order; no randomization or re-fit for error",
        "bench_slope_bounds_oct_per_v": [.98, 1.02],
        "runs": result,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Local directory containing the two pinned measurement files")
    print(json.dumps(characterize(parser.parse_args().source), indent=2))
