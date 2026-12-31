"""Longer nonimpulse diagnostic of known RLC tail refusals, not a gate change."""
import json
import subprocess

import numpy as np

from scripts import check_mna_ordered_series as study
from scripts import check_mna_ordered_series_holdout as holdout
from scripts import check_mna_series_variants as prior

SAMPLES=16384
NAMES=("weakly_damped","slow_loaded")


def stimulus():
    u=prior.stimulus()
    return np.pad(u,(0,SAMPLES-len(u)))


def run():
    rows=[]
    u=stimulus()
    for case,order,guard in holdout.POPULATION:
        if case.name not in NAMES:
            continue
        try:
            row=study.evaluate(case,order,guard,values=u)
            # An independent series reference at both boundaries, kept
            # separate from the original candidate qualification.
            ref={kind:prior.reference(case,kind,u) for kind in ("R","L","C")}
            refs={"node:out":ref[order[-1]],"capacitor:c1":ref["C"],"inductor:l1":ref["R"]/case.resistance}
            row["reference_terminals"]={name:{"original":float(trace[4095]),"extended":float(trace[-1])}
                                        for name,trace in refs.items()}
            rows.append(row)
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as exc:
            rows.append({"name":case.name+"-"+"".join(order),"status":"blocked","reason":str(exc)})
    return {"scope":"extended nonimpulse diagnostic only; original fixed gate unchanged",
            "original_samples":4096,"diagnostic_samples":SAMPLES,"population":len(rows),
            "status":"measured" if len(rows)==4 and all("probes" in r for r in rows) else "incomplete","cases":rows}


def main():
    report=run()
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="measured" else 1)


if __name__=="__main__":
    main()
