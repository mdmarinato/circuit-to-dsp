"""Continuous amplitude strata, same ordered active MNA and scalar limits."""
import json
import subprocess
from hashlib import sha256

import numpy as np

from circuit2vult.vultgen.linear_two_word import two_word_source
from scripts import check_mna_active_conservation as active
from scripts import check_mna_active_nonimpulse as nonimpulse
from scripts import check_mna_reduction as audit
from scripts.check_mna_native_render import series_nonimpulse_stimulus
from scripts.mna_waveform_receipt import peak_witness,waveform_sha

GAINS=(1/16,1.,4.)


def stimulus():
    base=series_nonimpulse_stimulus()
    return np.concatenate([base*g for g in GAINS])


def evaluate(case):
    model=active.build(case)
    u=stimulus()
    n=len(u)//len(GAINS)
    full,diagnostics=nonimpulse.full_reference(model,u)
    zero=np.zeros(len(u))
    def node(index):
        return full[:,index-1] if index else zero
    targets=[("node:"+name,name,"node",node(index)) for name,index in model.node_map.items() if name not in ("0","GND","in")]
    targets.extend(("capacitor:"+b.name,b.name,"capacitor",node(b.positive)-node(b.negative)) for b in model.capacitor_branches)
    targets.extend(("voltage_branch:"+b.name,b.name,"voltage_branch",full[:,b.row]) for b in model.voltage_branches)
    probes={}
    for label,name,kind,ref in targets:
        current=kind=="voltage_branch"
        unit="A/V" if current else "V/V"
        atol=audit.CURRENT_ATOL if current else audit.ATOL
        limit=audit.NATIVE_WAVEFORM_A if current else audit.NATIVE_WAVEFORM_V
        kernel=audit.reduce_independent_storage(model,name,probe=kind,equilibrate=True)
        source=two_word_source(kernel,ordered=True)
        js,js_identity=audit.render_filter(source,u)
        native_decimal,native_identity=audit.render_native(source,u)
        native=native_decimal.astype(np.float32).astype(float)
        sections=[]
        for i,gain in enumerate(GAINS):
            sl=slice(i*n,(i+1)*n)
            x,j,c,r=u[sl],js[sl],native[sl],ref[sl]
            reference=peak_witness(j,r,unit=unit)
            native_witness=peak_witness(j,c,unit=unit)
            floor=peak_witness(j,j.astype(np.float32).astype(float),unit=unit)
            js_ok=bool(np.allclose(j,r,atol=atol,rtol=audit.RTOL) and abs(j[-1])<=1e-10)
            native_ok=bool(native_witness["peak_abs"]<=limit and abs(c[-1])<=1e-8)
            sections.append({"gain":gain,"offset":i*n,"samples":n,"input_sha256":waveform_sha(x),
                             "reference_witness":reference,"native_witness":native_witness,"floor_witness":floor,
                             "reference_ratio":nonimpulse.ratio_witness(j,r,unit=unit,atol=atol,rtol=audit.RTOL),
                             "js_terminal":float(j[-1]),"native_terminal":float(c[-1]),"native_limit":limit,
                             "js_passed":js_ok,"native_passed":native_ok,
                             "floor_exceeds_limit":bool(floor["peak_abs"]>limit),
                             "native_at_floor":bool(floor["peak_abs"]==native_witness["peak_abs"])})
        probes[label]={"unit":unit,"source_sha256":sha256(source.encode()).hexdigest(),"js_identity":js_identity,
                       "native_identity":native_identity,"sections":sections}
    complete=all(s["js_passed"] and s["native_passed"] for p in probes.values() for s in p["sections"])
    return {"name":case.name,"status":"passed" if complete else "incomplete","rate":audit.FS,"samples":len(u),
            "input_sha256":waveform_sha(u),"reference_diagnostics":diagnostics,"probes":probes}


def run():
    rows=[]
    for case in active.POPULATION:
        try:rows.append(evaluate(case))
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            rows.append({"name":case.name,"status":"blocked","reason":str(exc)})
    sections=[]
    for i,gain in enumerate(GAINS):
        measured=[p["sections"][i] for r in rows for p in r.get("probes",{}).values()]
        sections.append({"gain":gain,"measured":len(measured),
                         "js_passed":sum(s["js_passed"] for s in measured),"native_passed":sum(s["native_passed"] for s in measured),
                         "floors_above_limit":sum(s["floor_exceeds_limit"] for s in measured),
                         "native_at_floor":sum(s["native_at_floor"] for s in measured)})
    return {"scope":"continuous ordered active amplitude strata; no product change","population":len(rows),
            "status":"passed" if all(r["status"]=="passed" for r in rows) else "incomplete",
            "sections":sections,"cases":rows}


def main():
    report=run()
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="passed" else 1)


if __name__=="__main__":
    main()
