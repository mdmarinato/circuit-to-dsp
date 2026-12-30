"""Prospective holdouts for the unchanged independent passive modal estimator."""
import json

import numpy as np

from scripts import check_mna_active_conservation as active
from scripts import check_mna_ordered_rc as rc
from scripts import check_mna_passive_tail_envelope as study
from scripts import check_mna_reduction as audit
from scripts import check_mna_series_variants as rlc

RC=(
    rc.fixture("grounded_long","grounded",47000.,100000.,220e-9,100e-9),
    rc.fixture("floating_asym_reverse","floating",100000.,2200.,220e-9,4.7e-9,reverse=True),
    rc.fixture("mixed_disparate","mixed",100.,220000.,4.7e-9,100e-9),
)
RLC=(
    rlc.Stratum("long_weak_damping",.47,.1,100e-9,("0.47","100m","100n")),
    rlc.Stratum("near_critical_above",200.000000001,.01,1e-6,("200.000000001","10m","1u")),
    rlc.Stratum("near_critical_below",199.999999999,.01,1e-6,("199.999999999","10m","1u")),
    rlc.Stratum("highly_overdamped",100000.,.01,100e-9,("100k","10m","100n")),
    rlc.Stratum("fast_weak_damping",22.,10e-6,1e-9,("22","10u","1n")),
)
ORDER=rlc.ORDERS[0]
REPEATED=active.Case("repeated_rc_estimator_guard",(active.VIN,
    active.Part("R1","R",("in","middle"),10000.),active.Part("C1","C",("middle","0"),47e-9),
    active.Part("R2","R",("in","out"),10000.),active.Part("C2","C",("out","0"),47e-9)))


def guard():
    try:
        study.rc_poles(REPEATED)
    except ValueError as exc:
        return {"name":REPEATED.name,"status":"guarded","reason":str(exc)}
    return {"name":REPEATED.name,"status":"failed"}


def run():
    rows=[]
    for case in RC:
        try:
            rows.append(study.measure(case,active.build(case),study.rc_poles(case)))
        except (ValueError,RuntimeError,np.linalg.LinAlgError) as exc:
            rows.append({"name":case.name,"status":"blocked","reason":str(exc)})
    for stratum in RLC:
        case=study.series_case(stratum,ORDER)
        try:
            _,model=audit.checked_rlc_model(rlc.deck(stratum,ORDER))
            rows.append(study.measure(case,model,study.rlc_poles(stratum),series=True))
        except (ValueError,RuntimeError,np.linalg.LinAlgError) as exc:
            rows.append({"name":case.name,"status":"blocked","reason":str(exc)})
    control=guard()
    predictions=[pred for row in rows for probe in row.get("probes",{}).values() for pred in probe["predictions"]]
    return {"scope":"prospective passive modal estimates; fixed algorithm and gates unchanged",
            "original_samples":4096,"diagnostic_samples":study.SAMPLES,"tail_start":study.START,
            "population":len(rows),"observations":sum(len(row.get("probes",{})) for row in rows),
            "estimates_outside_capture":sum(not p["estimate_within_capture"] for p in predictions),
            "status":"measured" if len(rows)==8 and all(row["status"]=="measured" for row in rows)
            and control["status"]=="guarded" else "incomplete","cases":rows,"control":control}


def main():
    report=run()
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="measured" else 1)


if __name__=="__main__":
    main()
