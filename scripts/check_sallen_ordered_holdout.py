"""Prospective ordered high-Q Sallen-Key boundary holdouts; no CLI change."""
import json
import subprocess

from circuit2vult.validate import UnverifiedBlock
from scripts.check_mna_sallen_key import Stratum
from scripts import check_sallen_two_word as prior
from scripts import check_sallen_product_migration as migration


POPULATION=(
    (Stratum("q_near_one_slow",100000.,100000.,47e-9,10e-9,("100k","100k","47n","10n")),False),
    (Stratum("q_near_one_mid",10000.,10000.,4.7e-9,1e-9,("10k","10k","4.7n","1n")),False),
    (Stratum("q_near_one_fast",1000.,1000.,4.7e-9,1e-9,("1k","1k","4.7n","1n")),False),
    (Stratum("signed_transition_low",10000.,10000.,10e-9,108e-12,("10k","10k","10n","108p")),False),
    (Stratum("signed_transition_high",10000.,10000.,10e-9,109e-12,("10k","10k","10n","109p")),False),
    (Stratum("asymmetric_r47",1000.,47000.,100e-9,1e-9,("1k","47k","100n","1n")),False),
    (Stratum("asymmetric_r47_swapped",47000.,1000.,100e-9,1e-9,("47k","1k","100n","1n")),False),
    (Stratum("asymmetric_r100",1000.,100000.,470e-9,2.2e-9,("1k","100k","470n","2.2n")),False),
    (Stratum("asymmetric_r100_reversed",1000.,100000.,470e-9,2.2e-9,("1k","100k","470n","2.2n")),True),
    (Stratum("slow_high_q",100000.,100000.,100e-9,470e-12,("100k","100k","100n","470p")),False),
    (Stratum("extreme_fast_weak_damping",1000.,1000.,100e-9,1e-12,("1k","1k","100n","1p")),False),
    (Stratum("extreme_slow_corner",1000000.,1000000.,100e-9,1e-9,("1Meg","1Meg","100n","1n")),False),
)


def run():
    if len(POPULATION)!=12 or not all(prior.high_q(c) for c,_ in POPULATION):
        raise ValueError("Prospective ordered population differs.")
    rows=[]
    for case,reverse in POPULATION:
        for form in ("direct","signed"):
            try:
                row=prior.evaluate(case,reverse=reverse,form=form,ordered=True)
                row["partition"]="prospective_ordered"
                rows.append(row)
            except (ValueError,OSError,RuntimeError,subprocess.SubprocessError,UnverifiedBlock) as exc:
                rows.append({"name":case.name+("-reversed" if reverse else ""),"form":form,
                             "partition":"prospective_ordered","status":"blocked","reason":str(exc),"candidate_passed":False})
    controls=migration.controls()
    summaries={}
    for form in ("direct","signed"):
        summary=migration.summarize([r for r in rows if r["form"]==form],controls,scope="prospective ordered "+form)
        summary.pop("cases")
        summaries[form]=summary
    return {"scope":"prospective ordered high-Q holdouts; no CLI changes",
            "population":len(POPULATION),"attempts":len(rows),"status":"passed" if all(s["status"]=="passed" for s in summaries.values()) else "incomplete",
            "summaries":summaries,"cases":rows}


def main():
    report=run()
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="passed" else 1)


if __name__=="__main__":
    main()
