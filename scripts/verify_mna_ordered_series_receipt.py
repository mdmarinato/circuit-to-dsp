"""Reconcile ordered passive mixed-unit receipts against the series reference."""
import argparse
import json
from pathlib import Path

import numpy as np

from circuit2vult.vultgen.linear_kernel import reduce_independent_storage,balance_lc_kernel
from circuit2vult.vultgen.linear_two_word import two_word_source
from scripts import check_mna_ordered_series as study
from scripts import check_mna_ordered_series_holdout as holdout
from scripts import check_mna_series_variants as prior
from scripts import check_mna_reduction as audit
from scripts.mna_frequency_receipt import require,digest,sha,finite,native_identity
from scripts.mna_waveform_receipt import validate_peak,waveform_sha
from scripts.verify_mna_active_receipt import is_binary32
from scripts.verify_sallen_signed_receipt import unique_object,invalid_constant,read_regular

SCOPES={"frozen":"ordered mixed-unit series RLC; no product change",
        "prospective":"prospective ordered series mixed-unit boundary cases; no product change"}


def verify_row(case,order,guard,row,*,profile):
    data=prior.deck(case,order)
    require(type(row) is dict and row.get("name")==case.name+"-"+"".join(order)
            and row.get("input_sha256")==digest(data) and row.get("expected_guard") is guard,
            "Series fixture input or scope differs.")
    try:
        _,model=audit.checked_rlc_model(data)
    except ValueError as exc:
        expected="guarded" if guard else "original_guarded"
        require(str(exc)=="Two-state coefficient or pole exceeds experimental bounds."
                and row.get("status")==expected and row.get("reason")==str(exc)
                and "probes" not in row,"Series original guard did not reproduce.")
        return None,expected
    require(not guard and row.get("input_stimulus_sha256")==waveform_sha(prior.stimulus()),
            "Series guard or stimulus differs.")
    u=prior.stimulus()
    nodes=("in","a","out","0")
    def orientation(branch,kind):
        i=order.index(kind)
        expected=(model.node_map[nodes[i]],model.node_map[nodes[i+1]])
        actual=(branch.positive,branch.negative)
        require(actual in (expected,expected[::-1]),"Series branch orientation differs.")
        return 1. if actual==expected else -1.
    cap,ind=model.capacitor_branches[0],model.inductor_branches[0]
    targets={"node:out":("out","node",prior.reference(case,order[-1],u)),
             "capacitor:"+cap.name:(cap.name,"capacitor",orientation(cap,"C")*prior.reference(case,"C",u)),
             "inductor:"+ind.name:(ind.name,"inductor",orientation(ind,"L")*prior.reference(case,"R",u)/case.resistance)}
    probes=row.get("probes")
    require(type(probes) is dict and probes.keys()==targets.keys(),"Series mixed-unit probe population differs.")
    flags=[]
    for label,(name,kind,ref) in targets.items():
        p=probes[label]
        current=kind=="inductor"
        unit="A/V" if current else "V/V"
        atol=audit.CURRENT_ATOL if current else audit.ATOL
        limit=audit.NATIVE_WAVEFORM_A if current else audit.NATIVE_WAVEFORM_V
        balanced,impedance=balance_lc_kernel(model,reduce_independent_storage(model,name,probe=kind))
        require(type(p) is dict and p.get("unit")==unit and p.get("impedance_scale")==impedance
                and type(p.get("forms")) is dict and p["forms"].keys()=={"single","ordered"},
                "Series probe unit, balance or forms differ.")
        pair={}
        for form,source in (("single",balanced.source()),("ordered",two_word_source(balanced,ordered=True))):
            evidence=p["forms"][form]
            require(type(evidence) is dict and evidence.get("source_sha256")==digest(source.encode())
                    and sha(evidence.get("js_identity")) and evidence.get("native_limit")==limit,
                    "Series source or limit differs.")
            native_identity(evidence.get("native_identity"))
            peak=evidence.get("js_reference")
            peak=validate_peak(peak,peak.get("peak_abs") if type(peak) is dict else None,
                               unit=unit,samples=len(u),limit=float("inf"),right_sha=waveform_sha(ref))
            require(peak["right"]==ref[peak["index"]],"Series reference sample differs.")
            wave=evidence.get("native_delta")
            wave=validate_peak(wave,wave.get("peak_abs") if type(wave) is dict else None,
                               unit=unit,samples=len(u),limit=float("inf"),left_sha=peak["left_sha256"])
            floor=evidence.get("float32_floor")
            floor=validate_peak(floor,floor.get("peak_abs") if type(floor) is dict else None,
                                unit=unit,samples=len(u),limit=float("inf"),left_sha=peak["left_sha256"])
            require(is_binary32(wave["right"]) and is_binary32(floor["right"])
                    and abs(floor["left"])<=np.finfo(np.float32).max and float(np.float32(floor["left"]))==floor["right"]
                    and floor["peak_abs"]<=wave["peak_abs"],"Series nearest float32 floor differs.")
            j,c=evidence.get("js_terminal"),evidence.get("native_terminal")
            require(finite(j) and is_binary32(c),"Series terminal value differs.")
            seen={}
            def bind(trace,index,value):
                key=(trace,index)
                require(key not in seen or seen[key]==value,"Overlapping series trace witness differs.")
                seen[key]=value
            for witness in (peak,wave,floor):
                bind(witness["left_sha256"],witness["index"],witness["left"])
                bind(witness["right_sha256"],witness["index"],witness["right"])
            bind(peak["left_sha256"],len(u)-1,j)
            bind(wave["right_sha256"],len(u)-1,c)
            # A compact absolute maximum below the existing absolute
            # limit is sufficient to certify the recorded pointwise
            # relative/absolute gate. Relative-only cases need full
            # waveform evidence; refuse rather than infer a pass.
            if peak["peak_abs"]<=atol:
                js_ok=bool(abs(j)<=1e-10)
            elif abs(j)>1e-10 or peak["peak_abs"]>atol+audit.RTOL*abs(peak["right"]):
                js_ok=False
            else:
                raise ValueError("Series reference needs stronger pointwise evidence.")
            native_ok=bool(wave["peak_abs"]<=limit and abs(c)<=1e-8)
            require(evidence.get("js_passed") is js_ok and evidence.get("native_passed") is native_ok,
                    "Series report pass flag differs.")
            pair[form]=(js_ok,native_ok)
        flags.append(pair)
    expected="passed" if all(all(p["ordered"]) for p in flags) else "incomplete"
    require(row.get("status")==expected,"Series case status differs.")
    return flags,expected


def verify(report,*,profile,remeasure=False):
    require(profile in SCOPES,"Choose the explicit series study population.")
    population=prior.population() if profile=="frozen" else holdout.POPULATION
    rows=report.get("cases") if type(report) is dict else None
    require(type(rows) is list and len(rows)==len(population) and report.get("scope")==SCOPES[profile]
            and report.get("population")==len(rows),"Series fixed population or scope differs.")
    results=[verify_row(case,order,guard,row,profile=profile) for (case,order,guard),row in zip(population,rows)]
    probes=[p for flags,_ in results if flags is not None for p in flags]
    statuses=[status for _,status in results]
    counts={key:statuses.count(key) for key in ("passed","guarded","original_guarded","incomplete","blocked","failed")}
    summary={f:{"measured":len(probes),"js_passed":sum(p[f][0] for p in probes),
                "native_passed":sum(p[f][1] for p in probes)} for f in ("single","ordered")}
    require(report.get("summary")==summary and (profile=="frozen" or report.get("counts")==counts),
            "Series summary differs.")
    passed=(counts["passed"]==15 and counts["guarded"]==1 if profile=="frozen" else
            counts["guarded"]==1 and counts["passed"]+counts["original_guarded"]==10 and counts["passed"]>0)
    require(report.get("status")==("passed" if passed else "incomplete"),"Series overall status differs.")
    if remeasure:
        require((study.run() if profile=="frozen" else holdout.run())==report,"Remeasured series receipt differs.")
    return {"verified":True,"profile":profile,"population":len(rows),"summary":summary,"counts":counts,
            "remeasured":remeasure,"authenticity":"not_verified"}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report",type=Path)
    parser.add_argument("--profile",choices=tuple(SCOPES),required=True)
    parser.add_argument("--remeasure",action="store_true")
    args=parser.parse_args()
    try:
        report=json.loads(read_regular(args.report,2*1024*1024),object_pairs_hook=unique_object,parse_constant=invalid_constant)
        print(json.dumps(verify(report,profile=args.profile,remeasure=args.remeasure),allow_nan=False))
    except (ValueError,TypeError,KeyError,OSError,OverflowError) as exc:
        parser.exit(1,f"Invalid ordered series research receipt: {exc}\n")


if __name__=="__main__":
    main()
