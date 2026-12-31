"""Ordered pair mixed-unit passive series RLC comparison; no product change."""
from hashlib import sha256
import json
import subprocess

import numpy as np

from circuit2vult.vultgen.linear_kernel import reduce_independent_storage,balance_lc_kernel
from circuit2vult.vultgen.linear_two_word import two_word_source
from scripts import check_mna_reduction as audit
from scripts import check_mna_series_variants as prior
from scripts.mna_waveform_receipt import peak_witness,waveform_sha


def evaluate(case,order,guard,*,values=None):
    data=prior.deck(case,order)
    row={"name":case.name+"-"+"".join(order),"expected_guard":guard,"input_sha256":sha256(data).hexdigest()}
    try:graph,model=audit.checked_rlc_model(data)
    except ValueError as exc:
        return {**row,"status":"guarded" if guard and str(exc)=="Two-state coefficient or pole exceeds experimental bounds." else "blocked",
                "reason":str(exc)}
    if guard:
        return {**row,"status":"failed","reason":"Expected independent-storage guard accepted."}
    u=prior.stimulus() if values is None else np.asarray(values,dtype=float)
    if u.ndim!=1 or not 1<=len(u)<=65536 or not np.isfinite(u).all():
        raise ValueError("Invalid bounded series study stimulus.")
    cap=model.capacitor_branches[0]
    ind=model.inductor_branches[0]
    # Original data's series orientation is from IN toward ground.
    nodes=("in","a","out","0")
    def orientation(branch,kind):
        i=order.index(kind)
        expected=(model.node_map[nodes[i]],model.node_map[nodes[i+1]])
        actual=(branch.positive,branch.negative)
        if actual not in (expected,expected[::-1]):
            raise ValueError("Series branch orientation differs.")
        return 1. if actual==expected else -1.
    targets=(("out","node",prior.reference(case,order[-1],u)),
             (cap.name,"capacitor",orientation(cap,"C")*prior.reference(case,"C",u)),
             (ind.name,"inductor",orientation(ind,"L")*prior.reference(case,"R",u)/case.resistance))
    results={}
    for name,kind,reference in targets:
        current=kind=="inductor"
        unit="A/V" if current else "V/V"
        kernel=reduce_independent_storage(model,name,probe=kind)
        balanced,impedance=balance_lc_kernel(model,kernel)
        single=balanced.source()
        ordered=two_word_source(balanced,ordered=True)
        variants={}
        for form,source in (("single",single),("ordered",ordered)):
            js,js_identity=audit.render_filter(source,u)
            cpp,identity=audit.render_native(source,u)
            native=cpp.astype(np.float32).astype(float)
            native_delta=peak_witness(js,native,unit=unit)
            floor=peak_witness(js,js.astype(np.float32).astype(float),unit=unit)
            limit=audit.NATIVE_WAVEFORM_A if current else audit.NATIVE_WAVEFORM_V
            js_passed=bool(np.allclose(js,reference,atol=audit.CURRENT_ATOL if current else audit.ATOL,rtol=audit.RTOL) and abs(js[-1])<=1e-10)
            native_passed=bool(native_delta["peak_abs"]<=limit and abs(native[-1])<=1e-8)
            variants[form]={"source_sha256":sha256(source.encode()).hexdigest(),"native_identity":identity,
                            "js_identity":js_identity,"js_reference":peak_witness(js,reference,unit=unit),
                            "native_delta":native_delta,"float32_floor":floor,"native_limit":limit,
                            "js_terminal":float(js[-1]),"native_terminal":float(native[-1]),
                            "js_passed":js_passed,"native_passed":native_passed}
        results[kind+":"+name]={"unit":unit,"impedance_scale":impedance,"forms":variants}
    return {**row,"status":"passed" if all(p["forms"]["ordered"]["js_passed"] and p["forms"]["ordered"]["native_passed"] for p in results.values())
            else "incomplete","input_stimulus_sha256":waveform_sha(u),"probes":results}


def run():
    rows=[]
    for case,order,guard in prior.population():
        try:rows.append(evaluate(case,order,guard))
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as exc:
            rows.append({"name":case.name+"-"+"".join(order),"expected_guard":guard,"status":"blocked","reason":str(exc)})
    probes=[p for row in rows for p in row.get("probes",{}).values()]
    summary={f:{"measured":len(probes),"js_passed":sum(p["forms"][f]["js_passed"] for p in probes),
                "native_passed":sum(p["forms"][f]["native_passed"] for p in probes)} for f in ("single","ordered")}
    return {"scope":"ordered mixed-unit series RLC; no product change","population":len(rows),"summary":summary,
            "status":"passed" if sum(r["status"]=="passed" for r in rows)==15 and sum(r["status"]=="guarded" for r in rows)==1 else "incomplete",
            "cases":rows}


def main():
    report=run()
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="passed" else 1)


if __name__=="__main__":
    main()
