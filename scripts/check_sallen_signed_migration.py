"""Signed observable-coordinate study with prospective held-out strata."""
import json
import subprocess

from circuit2dsp.second_order import experimental_sallen_key_signed_delta_source
from circuit2vult.validate import UnverifiedBlock
from scripts.check_mna_sallen_key import Stratum
from scripts import check_sallen_product_migration as migration


# Selection is fixed by sign of trace (q<1), not by fitting a measured
# threshold. Freeze these additional cases before evaluation.
HOLDOUT=(
    Stratum("boundary_below",10000.,10000.,1.03e-9,1.03e-9,("10k","10k","1.03n","1.03n")),
    Stratum("boundary_above",10000.,10000.,1.05e-9,1.05e-9,("10k","10k","1.05n","1.05n")),
    Stratum("boundary_high_q_below",10000.,10000.,10e-9,105e-12,("10k","10k","10n","105p")),
    Stratum("boundary_high_q_above",10000.,10000.,10e-9,110e-12,("10k","10k","10n","110p")),
    Stratum("fast_weak_damping",1000.,1000.,47e-9,22e-12,("1k","1k","47n","22p")),
    Stratum("very_fast_overdamped",1000.,2200.,22e-12,470e-12,("1k","2.2k","22p","470p")),
    Stratum("slow_extra_high_q",47000.,47000.,470e-9,2.2e-9,("47k","47k","470n","2.2n")),
    Stratum("slow_dominant",220000.,47000.,4.7e-9,22e-9,("220k","47k","4.7n","22n")),
    Stratum("scaled_high_corner",10000.,10000.,10e-12,10e-12,("10k","10k","10p","10p")),
)
HOLDOUT_POPULATION=tuple((case,False) for case in HOLDOUT)+((HOLDOUT[2],True),)
POPULATION=migration.POPULATION+HOLDOUT_POPULATION


def evaluate(case,*,reverse=False):
    result=migration.evaluate(case,reverse=reverse,
                              source_factory=experimental_sallen_key_signed_delta_source)
    q=case.r1*case.r2*case.c1*case.c2*96000**2
    return {**result,"selection":"alternating_complement" if q<1 else "positive_delta",
            "q":q,"partition":"holdout" if any(case==c for c in HOLDOUT) else "prior"}


def run():
    rows=[]
    for case,reverse in POPULATION:
        try:
            rows.append(evaluate(case,reverse=reverse))
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError,UnverifiedBlock) as exc:
            rows.append({"name":case.name+("-reversed" if reverse else ""),
                         "status":"blocked","reason":str(exc),"candidate_passed":False,
                         "partition":"holdout" if any(case==c for c in HOLDOUT) else "prior"})
    report=migration.summarize(rows,migration.controls(),
                              scope="signed observable recurrence; original source untouched")
    report["partitions"]={}
    for name in ("prior","holdout"):
        part=[r for r in rows if r["partition"]==name]
        report["partitions"][name]={"population":len(part),
                                    "eligible":sum(r.get("baseline",{}).get("status")=="passed" for r in part),
                                    "qualified":sum(r["candidate_passed"] for r in part)}
    return report


def main():
    report=run()
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="passed" else 1)


if __name__=="__main__":
    main()
