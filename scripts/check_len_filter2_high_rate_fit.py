"""Mathematical higher-rate direct-coordinate fit feasibility, not resampling.

Same frozen training and independent holdouts as CP365, same fit orders and
thresholds. No holdout refit, no compiled or physical claim. Preserve all prior
8x refusals and use this only to select candidate rates for future execution.
"""
import json
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_len_filter2_output_fit import fit, evaluate, TRAIN, HOLDOUT, ORDERS, LIMITS, SCALE_HZ
from scripts.check_len_filter2_fit_holdout import FIT_SHA, FREQS, key
from scripts.check_len_filter2_discrete import HOLDOUT_SHA, compare
from scripts.check_len_filter2_direct_discrete_fit import coordinates

RATES = (768000, 1536000, 3072000, 6144000)
PRIOR_SHA = "e62e3470cec17015e160700d4196eaa5a36cc13f67731d2bab1e73d688cc75ea"


def measure():
    def verified(name, sha):
        raw = (ROOT/"database/source-revision-audits"/name).read_bytes()
        if sha256(raw).hexdigest() != sha:
            raise ValueError("Exact reference receipt differs.")
        return json.loads(raw)
    train = verified("len-filter2-output-fit-361.json", FIT_SHA)
    hold = verified("len-filter2-fit-holdout-362.json", HOLDOUT_SHA)
    old = verified("len-filter2-direct-discrete-fit-365.json", PRIOR_SHA)
    independent = {key(v): v for v in hold["rows"]}
    rows = []
    for case in train["sources"]:
        config = key(case)
        ta = np.array([complex(*v) for v in case["training_AC_v"]])
        ha = np.array([complex(*v) for v in case["holdout_AC_v"]])
        hb = np.array([complex(*v) for v in independent[config]["actual_AC_v"]])
        for rate in RATES:
            for n,d in ORDERS:
                candidate = fit(coordinates(TRAIN, rate), ta, n,d)
                row = {"channel": config[0], "mode": config[1],
                       "frequency_resistance_fraction": config[2], "Q_resistance_fraction": config[3],
                       "rate_hz": rate, "order": [n,d], "fit": candidate, "two_holdouts_pass": False}
                if candidate["status"] == "fit":
                    r1 = compare(evaluate(candidate, coordinates(HOLDOUT, rate)), ha)
                    r2 = compare(evaluate(candidate, coordinates(FREQS, rate)), hb)
                    row.update(holdout1=r1, holdout2=r2, two_holdouts_pass=r1["pass"] and r2["pass"])
                rows.append(row)
    def counts(pop, rates):
        return [{"rate_hz": rate, "any_order_conditions": len({key(v) for v in pop
                if v["rate_hz"] == rate and v["two_holdouts_pass"]}),
                "order_5_6_conditions": sum(v["rate_hz"] == rate and v["order"] == [5,6] and
                                           v["two_holdouts_pass"] for v in pop)}
                for rate in rates]
    return {
        "scope": "mathematical_higher_rate_direct_discrete_fit_same_frozen_reference",
        "training_receipt_sha256": FIT_SHA, "holdout_receipt_sha256": HOLDOUT_SHA,
        "prior_lower_rate_receipt_sha256": PRIOR_SHA, "training_hz": TRAIN,
        "holdout1_hz": HOLDOUT, "holdout2_hz": FREQS, "rates_hz": RATES,
        "orders": ORDERS, "scale_hz": SCALE_HZ, "limits_db_deg": LIMITS,
        "channel_conditions": len(train["sources"]), "rows": rows,
        "prior_counts": counts(old["rows"], old["rates_hz"]), "higher_rate_counts": counts(rows,RATES),
        "original_lower_rate_refusals_retained": True, "actual_resampling_qualified": False,
        "compiled_DSP_qualified": False, "whole_circuit_DSP_qualified": False, "physical_fidelity": "not_run",
    }


if __name__ == "__main__":
    print(json.dumps(measure(), sort_keys=True, separators=(",", ":"), allow_nan=False))
