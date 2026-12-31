"""Compare explicit double-word forms on high-Q cases, not an export option."""
import argparse
import json
import subprocess

from circuit2dsp.sallen_precision import experimental_two_word_sallen_source
from circuit2vult.validate import UnverifiedBlock
from scripts.check_mna_sallen_key import Stratum
from scripts import check_sallen_signed_migration as prior
from scripts import check_sallen_product_migration as migration


def high_q(case):
    p=(case.r1+case.r2)*case.c2*96000
    q=case.r1*case.r2*case.c1*case.c2*96000**2
    return p*p<q


# Freeze prospective high-Q cases, chosen by Q>1 and q conditioning.
HOLDOUT=(
    Stratum("high_q_trace_positive",10000.,10000.,10e-9,150e-12,("10k","10k","10n","150p")),
    Stratum("high_q_trace_negative",10000.,10000.,10e-9,68e-12,("10k","10k","10n","68p")),
    Stratum("high_q_trace_positive_farther",10000.,10000.,10e-9,200e-12,("10k","10k","10n","200p")),
    Stratum("fast_weaker_damping",1000.,1000.,68e-9,15e-12,("1k","1k","68n","15p")),
    Stratum("fast_damped_comparison",1000.,1000.,33e-9,22e-12,("1k","1k","33n","22p")),
)
RETAINED=tuple((s,rev) for s,rev in prior.POPULATION if high_q(s))
EXCLUDED=tuple((s,rev) for s,rev in prior.POPULATION if not high_q(s))
POPULATION=RETAINED+tuple((s,False) for s in HOLDOUT)


def evaluate(case,*,reverse=False,form,ordered=False):
    row=migration.evaluate(case,reverse=reverse,
                           source_factory=lambda graph:experimental_two_word_sallen_source(graph,form=form,ordered=ordered))
    return {**row,"form":form,"partition":"holdout" if case in HOLDOUT else "prior"}


def run(*,ordered=False):
    rows=[]
    for case,reverse in POPULATION:
        for form in ("direct","signed"):
            try:
                rows.append(evaluate(case,reverse=reverse,form=form,ordered=ordered))
            except (ValueError,OSError,RuntimeError,subprocess.SubprocessError,UnverifiedBlock) as exc:
                rows.append({"name":case.name+("-reversed" if reverse else ""),
                             "form":form,"partition":"holdout" if case in HOLDOUT else "prior",
                             "status":"blocked","reason":str(exc),"candidate_passed":False})
    controls=migration.controls()
    summaries={}
    for form in ("direct","signed"):
        summaries[form]=migration.summarize([r for r in rows if r["form"]==form],controls,
                                             scope=("explicit ordered two-word " if ordered else "explicit two-word ")+form)
        summaries[form].pop("cases")
    return {"scope":"bounded high-Q ordered two-word precision experiment; no CLI change" if ordered else "bounded high-Q two-word precision experiment; no CLI change",
            "status":"passed" if any(r["status"]=="passed" for r in summaries.values()) else "incomplete",
            "prior_high_q_population":len(RETAINED),"prior_excluded":len(EXCLUDED),
            "excluded_names":[s.name+("-reversed" if rev else "") for s,rev in EXCLUDED],
            "holdout_population":len(HOLDOUT),"summaries":summaries,"cases":rows}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ordered",action="store_true",help="Explicit binary-operation intermediate candidate")
    report=run(ordered=parser.parse_args().ordered)
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="passed" else 1)


if __name__=="__main__":
    main()
