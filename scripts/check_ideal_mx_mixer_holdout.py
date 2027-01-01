"""Held-out ten-cell ideal Vult versus actual independent finite-gain ngspice."""
import json
import random
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.ideal_mx_mixer import validate_frame
from scripts.check_bmc049_mx_expansion import deck, run
from scripts.check_ideal_mx_mixer import render

PRIOR = "8bdf32b123855dc792bafc43658b588fc7adf40278ec6f718ba2c637712b62f2"
SPICE_PRIOR = "a434bddd13567a2827a59de918cf086900c8ef0f07dfb8e7121b17680c75f1c0"
V_LIMIT = 5e-6
I_LIMIT = 1e-10


def fixtures():
    rng = random.Random(707)
    fractions = (0., .125, .25, .375, .5, .625, .75, .875, 1.)
    signals = (-.1, -.08, -.015, 0., .025, .056, .1)
    rows = [[*(rng.choice(signals) for _ in range(10)),
             *(rng.choice(fractions) for _ in range(10))] for _ in range(128)]
    # Explicit equal/opposite paired cross-board and donor-only held-outs.
    rows += [[*(.073 if j == i else -.073 if j == i+5 else 0. for j in range(10)), *([1.] * 10)]
             for i in range(5)]
    rows += [[*(.081 if j == i else 0. for j in range(10)), *([.75] * 10)]
             for i in range(5, 10)]
    rows += [[*([.093] * 10), *([.5] * 10)], [0.] * 20]
    return [validate_frame(row) for row in rows]


def measure():
    for name, digest in (("ideal-mx-mixer-705.json", PRIOR), ("bmc049-mx-expansion-704.json", SPICE_PRIOR)):
        raw = (ROOT / "database/source-revision-audits" / name).read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError("Exact prior evidence differs")
    frames = fixtures()
    target = []
    for row in frames:
        actual = run(deck(row[10:], 1000., 100000., row[:10]))
        target.append(actual[:10] + actual[-2:])
    want = np.asarray(target)
    j, c = render(frames)
    rows = []
    for i, frame in enumerate(frames):
        err = {}
        for name, host in (("JS", j), ("native", c)):
            err[name] = {"voltage_max_error_v": float(np.max(abs(host[i,:11]-want[i,:11]))),
                         "current_error_a": float(abs(host[i,11]-want[i,11]))}
        rows.append({"frame": frame, "ngspice": want[i].tolist(), "JS": j[i].tolist(),
                     "native": c[i].tolist(), "errors": err,
                     "pass": all(e["voltage_max_error_v"] <= V_LIMIT and e["current_error_a"] <= I_LIMIT for e in err.values())})
    return {"scope": "original_generic_ten-cell_heldout_independent_finite_gain_SPICE",
            "prior_receipt_sha256": PRIOR, "spice_receipt_sha256": SPICE_PRIOR,
            "frames": len(rows), "scalar_comparisons_per_host": int(want.size),
            "voltage_limit_v": V_LIMIT, "current_limit_a": I_LIMIT,
            "passes": sum(r["pass"] for r in rows), "rows": rows,
            "whole_circuit_DSP_qualified": False, "actual_expansion_hardware_qualified": False,
            "physical_fidelity": "not_run"}


if __name__ == "__main__":
    print(json.dumps(measure(), sort_keys=True, separators=(",", ":"), allow_nan=False))
