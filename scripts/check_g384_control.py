"""Inspect only pinned SSL G384 numeric gain telemetry, never audio tracks."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys

REVISION = "64f1aebb431da651fa0792956eade9516fb35ef3"
META = {
    "metadata_cal": "e0ec00f344a45ae3956de754acfad3422f12aa74efbc2f5906bf5b2be015053e",
    "metadata_cal_inputs": "489a6258ddf52c9670086ca4d554ac880faaf82d17850e4bf3ab51c49262fa00",
    "metadata_permutation": "9dac4480c8ffbe26864badbe957184a75ae59c954a185685c7bf93ab7f35e21b",
}
PAIR = {
    "burst_1000Hz_0.01sec": (0.01, "4da99c9fcc11eaccd844615cde7f86ba505e36b6712e06674ff2c95a6bd7d20b"),
    "burst_1000Hz_1sec": (1.0, "b1066c6a1ccaf1d0bf17d5338905a6049923c5200f25ae2f1e1163fb969f7e3b"),
}
FS = 44100


def read_pinned(path, sha256):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha256:
        raise ValueError(f"SHA-256 mismatch: {path.name}")
    return data


def unique(rows, description):
    if len(rows) != 1:
        raise ValueError(f"Expected one {description}, got {len(rows)}")
    return rows[0]


def metadata(root):
    import pyarrow.parquet as pq

    def rows(table):
        return pq.ParquetFile(io.BytesIO(
            read_pinned(root / "metadata" / (table + ".parquet"), META[table])
        )).read(use_threads=False).to_pylist()

    config = unique([
        r for r in rows("metadata_permutation")
        if r["release_mode"] == "auto" and r["release_time_nom_sec"] is None
        and r["ratio"] == 2 and r["attack_time_nom_sec"] == 0.0001
    ], "Auto / 2:1 / 0.1 ms capture")
    runs = rows("metadata_cal")
    stimuli = rows("metadata_cal_inputs")
    selection = []
    for name, (duration, sha256) in PAIR.items():
        run = unique([r for r in runs if r["permutation_id"] == config["permutation_id"]
                      and r["name"] == name], name)
        stimulus = unique([r for r in stimuli if r["name"] == name], name)
        for r in (run, stimulus):
            if (r["signal_type"], r["feature_length_sec"], r["frequency"],
                r["fs"], r["num_channels"]) != ("burst", duration, 1000, FS, 1):
                raise ValueError(f"Unexpected burst type/settings: {name}")
        expected = f'calibration_signals/cv/p002/{name}_p002.wav'
        if config["permutation_id"] != "p002" or run["cv_path"] != expected:
            raise ValueError("Unapproved non-control asset path")
        selection.append({
            "duration_s": duration, "carrier_hz": 1000,
            "on_db": stimulus["on_dB"], "off_db": stimulus["off_dB"],
            "path": expected, "sha256": sha256,
        })
    short, long = selection
    if (short["on_db"], short["off_db"]) != (long["on_db"], long["off_db"]):
        raise ValueError("Burst levels are not matched")
    if not short["off_db"] < short["on_db"]:
        raise ValueError("Burst must have a lower off level")
    return {
        "revision": REVISION, "scope": "Numeric gain telemetry, not EDA or plugin",
        "status": "metadata_verified", "units": "gain dB",
        "config": {key: config[key] for key in (
            "permutation_id", "release_mode", "ratio", "attack_time_nom_sec",
            "threshold_dB", "makeup_gain_dB", "Tau_release_fast_s", "Tau_release_slow_s",
        )},
        "selection": selection,
    }


def measure(samples, duration):
    import numpy as np

    if samples.shape != (30 * FS,) or samples.dtype.kind != "f" or samples.dtype.itemsize != 4:
        raise ValueError("Expected 30 s mono float32 numeric gain")
    if not np.isfinite(samples).all() or np.max(np.abs(samples)) > 100:
        raise ValueError("Non-finite or implausible gain dB")
    # Convert signed gain to positive reduction relative to the pre-burst baseline.
    baseline = float(np.median(samples[:FS // 10]))
    reduction = baseline - samples
    # 1 ms means reject individual-sample noise as the timing marker.
    block = FS // 1000
    frames = reduction[:len(reduction) // block * block].reshape(-1, block).mean(axis=1)
    if float(np.std(frames[:FS // 10 // block])) > 0.1:
        raise ValueError("Baseline is not quiet enough to recover onset")
    active = np.flatnonzero((frames[:-1] >= 0.25) & (frames[1:] >= 0.25))
    if not len(active):
        raise ValueError("No sustained attenuation onset")
    onset = int(active[0] * block)
    off = onset + round(duration * FS)

    def window(start_s, stop_s):
        i, j = off + round(start_s * FS), off + round(stop_s * FS)
        if i < 0 or j > len(samples):
            raise ValueError("Post-burst window exceeds capture")
        return float(np.mean(reduction[i:j]))

    initial = window(.008, .012)
    retain = window(.280, .320)
    if initial < .25:
        raise ValueError("Insufficient attenuation for a normalized comparison")
    return {
        "onset_s": onset / FS, "near_release_db": initial,
        "tail_db": retain, "tail_retained_fraction": retain / initial,
    }


def evaluate(root, report):
    import scipy.io.wavfile as wavfile

    observations = []
    for item in report["selection"]:
        rate, samples = wavfile.read(io.BytesIO(read_pinned(root / item["path"], item["sha256"])))
        if rate != FS:
            raise ValueError("Control sample rate does not match metadata")
        observations.append(measure(samples, item["duration_s"]))
    short, long = observations
    if abs(short["onset_s"] - long["onset_s"]) > .005:
        raise ValueError("Feature onsets differ by more than 5 ms")
    delta = long["tail_retained_fraction"] - short["tail_retained_fraction"]
    return {
        **report, "status": "measured_signed_contrast" if delta > .05 else "contrast_not_supported",
        "short": short, "long": long, "long_minus_short_retained_fraction": delta,
        "required_positive_delta": .05,
        "alignment": "CV-derived onset plus nominal burst duration; not sample-accurate audio alignment",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Local snapshot; no audio tracks required")
    parser.add_argument("--measure", action="store_true", help="Read only the two allowed numeric CV containers")
    args = parser.parse_args(argv)
    try:
        report = metadata(args.root)
        if args.measure:
            report = evaluate(args.root, report)
    except (OSError, ImportError, KeyError, ValueError) as error:
        print(json.dumps({"status": "blocked", "reason": str(error)}))
        return 2
    print(json.dumps(report, indent=2))
    return 1 if report["status"] == "contrast_not_supported" else 0


if __name__ == "__main__":
    sys.exit(main())
