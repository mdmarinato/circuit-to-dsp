"""Compare actual Studio downloads with independently written reference decks."""

import argparse
from hashlib import sha256
import json
from math import log10
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2vult.validate import compare_filter, impulse


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("downloads", type=Path)
    parser.add_argument("--case", choices=("authored", "len-popp"), required=True)
    args = parser.parse_args()
    # Defined independently of the imported topology and its gain evidence.
    if args.case == "authored":
        by_jack = {"J7": 10_000, "J3": 20_000}
        shunt = 2_200
    else:
        by_jack = {"J1": 10_000, "J2": 10_000}
        shunt = 1_200
    files = sorted(args.downloads.glob("*.vult"))
    assert len(files) == 8, "Expected two directions and two loads from both mounts."
    rows = []
    for file in files:
        name = file.stem
        result = json.loads(file.with_suffix(".json").read_text())
        model = result["model"]
        source = file.read_text()
        assert sha256(file.read_bytes()).hexdigest() == model["vult_sha256"]
        a, b = by_jack[model["input_jack"]], by_jack[model["output_jack"]]
        rload = model["load_ohms"]
        reference = f"R10 in common {a}\nR11 common out {b}\nR12 common 0 {shunt}\nR13 out 0 {rload}"
        valid = compare_filter(name, reference, source)
        assert valid.passou, valid.detalhes["errors"]
        samples, _ = impulse(source)
        gain = float(samples.sum())
        expected = shunt * (b + rload) / (shunt + b + rload)
        theoretical = expected / (a + expected) * rload / (b + rload)
        assert abs(gain - theoretical) < 1e-8
        assert abs(model["gain"] - theoretical) < 1e-12
        rows.append({"file": file.name, "input": model["input_jack"], "output": model["output_jack"],
                     "load_ohms": rload, "gain_db": 20 * log10(gain),
                     "max_error_vs_ngspice_db": valid.max_diff, "vult_sha256": model["vult_sha256"]})
    print(json.dumps({"case": args.case, "scope": "software only", "results": rows}, indent=2))


if __name__ == "__main__":
    main()
