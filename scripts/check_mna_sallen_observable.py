"""Separate scalar Sallen-Key observable recurrence; no default export change."""
import json
from hashlib import sha256
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from circuit2dsp.circuit_graph import to_netlist
from circuit2dsp.second_order import experimental_sallen_key_delta_source
from circuit2vult.automatic import convert
from circuit2vult.validate import compare_filter, UnverifiedBlock
from circuit2vult.vultgen.linear_kernel import reduce_independent_storage
from scripts.check_mna_native_render import render_native,series_nonimpulse_stimulus
from scripts.check_mna_reduction import FS,HZ,NATIVE_VOLTAGE_ATOL,NATIVE_RTOL,NATIVE_WAVEFORM_V
from scripts.check_mna_sallen_key import STRATA,analytic,checked_model,deck
from scripts.report_rc_fidelity import render_filter
from scripts.spice_decks import ac_responses


def evaluate(case,*,reverse=False):
    data=deck(case,reverse=reverse)
    graph,model=checked_model(data)
    source=experimental_sallen_key_delta_source(graph)
    mna=reduce_independent_storage(model,"out").compensated_source()
    with TemporaryDirectory(prefix="c2d-sallen-observable-") as temp:
        path,out=Path(temp)/"owned.cir",Path(temp)/"product"
        path.write_bytes(data)
        report=convert(path,out)
        if (report["status"]!="passed" or report["input_sha256"]!=sha256(data).hexdigest()
                or (out/"circuit.cir").read_text()!=to_netlist(graph)):
            raise ValueError("Original product gate or input identity failed.")
        product=(out/"Circuit.vult").read_text()

    values=series_nonimpulse_stimulus()
    js,_=render_filter(source,values)
    native,identity=render_native(source,values)
    independent,_=render_filter(mna,values)
    original,_=render_filter(product,values)
    impulse=np.zeros(8192);impulse[0]=1.
    impulse_js,_=render_filter(source,impulse)
    impulse_cpp,impulse_identity=render_native(source,impulse)
    if identity["generated_cpp_sha256"]!=impulse_identity["generated_cpp_sha256"]:
        raise ValueError("Native source identity changed across stimuli.")
    mapped=FS/np.pi*np.tan(np.pi*HZ/FS)
    proxy=np.array(ac_responses({"owned":data.decode()},mapped)["owned"])
    basis=np.exp(-2j*np.pi*HZ[:,None]*np.arange(len(impulse))/FS)
    peak=lambda a,b:float(np.max(abs(a-b)))
    metrics={"js_vs_analytic_v":peak(js,analytic(case,values)),
             "js_vs_compensated_mna_v":peak(js,independent),
             "native_vs_js_v":peak(native,js),
             "js_vs_original_product_v":peak(js,original),
             "native_impulse_vs_js_v":peak(impulse_cpp,impulse_js),
             "native_vs_proxy_v_per_v":peak(basis@impulse_cpp,proxy)}
    existing=compare_filter(case.name,data.decode(),source).passou
    ok=(existing and metrics["js_vs_analytic_v"]<=1e-10
        and metrics["js_vs_compensated_mna_v"]<=1e-10
        and metrics["native_vs_js_v"]<=NATIVE_WAVEFORM_V
        and metrics["native_impulse_vs_js_v"]<=NATIVE_WAVEFORM_V
        and abs(impulse_js[-1])<=1e-10 and abs(impulse_cpp[-1])<=1e-8
        and np.allclose(basis@impulse_cpp,proxy,atol=NATIVE_VOLTAGE_ATOL,rtol=NATIVE_RTOL))
    return {"name":case.name+("-reversed" if reverse else ""),
            "input_sha256":sha256(data).hexdigest(),"metrics":metrics,
            "native_identity":identity,"independent_passed":bool(ok),
            "original_equivalence_passed":metrics["js_vs_original_product_v"]<=1e-10}


def main():
    rows=[]
    for case,reverse in [(s,False) for s in STRATA]+[(STRATA[0],True)]:
        try:
            rows.append(evaluate(case,reverse=reverse))
        except (ValueError,OSError,UnverifiedBlock,subprocess.SubprocessError) as exc:
            rows.append({"name":case.name+("-reversed" if reverse else ""),
                         "status":"blocked","reason":str(exc),
                         "independent_passed":False,"original_equivalence_passed":False})
    complete=all(r["independent_passed"] and r["original_equivalence_passed"] for r in rows)
    print(json.dumps({"scope":"experimental scalar Sallen-Key; no product profile change",
                      "status":"passed" if complete else "incomplete","cases":rows},indent=2,allow_nan=False))
    raise SystemExit(0 if complete else 1)


if __name__=="__main__":
    main()
