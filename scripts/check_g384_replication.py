"""Replicate the fixed p002 gain-control method on three preregistered captures."""
import argparse
import io
import json
from pathlib import Path
import sys

if __package__:
    from .check_g384_control import FS, META, REVISION, evaluate, read_pinned, unique
else:
    from check_g384_control import FS, META, REVISION, evaluate, read_pinned, unique

# Settings matched by metadata before any of the six CV payloads were read.
# IDs are a second cross-check, not how settings are selected.
SETTINGS = {
    "p000": ("single", 2, .0001, .1),
    "p005": ("auto", 2, .001, None),
    "p011": ("auto", 4, .0001, None),
}
DIGESTS = {
    "p000": (
        "149f62e45bc7b58e5dc8c4051f4dc2773a363dc5d4dccbf6e12b638f77177efe",
        "715c06f88a2fc671a122f18ce25cbe8b9b2711ceeb248c0da29a612161695c4b",
    ),
    "p005": (
        "ee7085d57f84b78fc649a6f5d9ed4f51786f9336c19a2bb3ff0e62f765a0192a",
        "97bcc378e3da3124e6952d728ef23c21f8e8cba55d68bd97dae97811b2e696c6",
    ),
    "p011": (
        "b49f7d21f6fe5bfc229f95857eb6524e2314b3bcc0b383d3555f3e5b350a8399",
        "ba9180097b046a225ed701e1b7c73f8b80ac7a8b07cbe9adbf24ce17175c2045",
    ),
}


def inputs(root):
    import pyarrow.parquet as pq

    def rows(table):
        return pq.ParquetFile(io.BytesIO(read_pinned(
            root / "metadata" / (table + ".parquet"), META[table]
        ))).read(use_threads=False).to_pylist()

    permutations = rows("metadata_permutation")
    captures = rows("metadata_cal")
    stimuli = rows("metadata_cal_inputs")
    results = {}
    for pin, settings in SETTINGS.items():
        config = unique([r for r in permutations if tuple(r[k] for k in (
            "release_mode", "ratio", "attack_time_nom_sec", "release_time_nom_sec",
        )) == settings], f"capture settings {settings}")
        if config["permutation_id"] != pin:
            raise ValueError("Unexpected permutation ID")
        selected = []
        for duration, sha256 in zip((.01, 1), DIGESTS[pin]):
            name = f"burst_1000Hz_{duration:g}sec"
            capture = unique([r for r in captures
                              if r["permutation_id"] == pin and r["name"] == name], name)
            stimulus = unique([r for r in stimuli if r["name"] == name], name)
            for row in (capture, stimulus):
                if tuple(row[k] for k in ("signal_type", "feature_length_sec",
                                          "frequency", "fs", "num_channels")) != (
                                              "burst", duration, 1000, FS, 1):
                    raise ValueError("Unexpected burst signal type or units")
            path = f"calibration_signals/cv/{pin}/{name}_{pin}.wav"
            if capture["cv_path"] != path:
                raise ValueError("Unapproved non-control asset path")
            selected.append({
                "duration_s": duration, "on_db": stimulus["on_dB"],
                "off_db": stimulus["off_dB"], "path": path, "sha256": sha256,
            })
        for state in ("on_db", "off_db"):
            if selected[0][state] != selected[1][state]:
                raise ValueError("Stimulus levels are not matched")
        if not selected[0]["off_db"] < selected[0]["on_db"]:
            raise ValueError("Burst must have a lower off level")
        results[pin] = {
            "status": "metadata_verified", "config": {k: config[k] for k in (
                "permutation_id", "ratio", "attack_time_nom_sec",
                "release_time_nom_sec", "release_mode", "threshold_dB",
                "makeup_gain_dB", "Tau_release_fast_s", "Tau_release_slow_s",
            )}, "selection": selected,
        }
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--metadata-only", action="store_true")
    args = parser.parse_args(argv)
    try:
        runs = inputs(args.root)
    except (OSError, ImportError, KeyError, ValueError) as error:
        print(json.dumps({"status": "blocked", "reason": str(error)}))
        return 2

    report = {
        "revision": REVISION, "scope": "G384 calibrated numeric CV only",
        "units": "gain dB", "runs": runs,
    }
    if not args.metadata_only:
        for key, run in runs.items():
            try:
                runs[key] = evaluate(args.root, run)
                if key == "p000":
                    runs[key]["status"] = "observed_fixed_release_control"
            except (OSError, ImportError, KeyError, ValueError) as error:
                runs[key] = {**run, "status": "blocked", "reason": str(error)}
        field = "long_minus_short_retained_fraction"
        if field in runs["p000"]:
            report["auto_minus_fixed_delta"] = {
                key: runs[key][field] - runs["p000"][field]
                for key in ("p005", "p011") if field in runs[key]
            }
    print(json.dumps(report, indent=2))
    if any(run["status"] == "blocked" for run in runs.values()):
        return 2
    return 1 if any(run["status"] == "contrast_not_supported" for run in runs.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
