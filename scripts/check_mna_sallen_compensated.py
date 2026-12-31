"""Investigate compensated ideal-feedback states without changing any export profile."""

import json
from hashlib import sha256
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from circuit2dsp.circuit_graph import to_netlist
from circuit2vult.automatic import convert
from circuit2vult.validate import compare_filter, UnverifiedBlock
from circuit2vult.vultgen.linear_kernel import reduce_independent_storage
from scripts.check_mna_native_render import COMPILER,render_native,series_nonimpulse_stimulus
from scripts.check_mna_reduction import FS,HZ,NATIVE_VOLTAGE_ATOL,NATIVE_RTOL,NATIVE_WAVEFORM_V
from scripts.check_mna_sallen_key import STRATA,analytic,checked_model,deck
from scripts.report_rc_fidelity import render_filter
from scripts.spice_decks import ac_responses
from scripts.check_mna_second_order_precision import direct_form_literals,emulate


def evaluate(case,*,reverse=False):
    data=deck(case,reverse=reverse)
    graph,model=checked_model(data)
    k=reduce_independent_storage(model,"out")
    baseline=k.source()
    compensated=k.compensated_source()
    values=series_nonimpulse_stimulus()
    expected=analytic(case,values)
    standard_js,_=render_filter(baseline,values)
    standard_cpp,_=render_native(baseline,values)
    candidate_js,_=render_filter(compensated,values)
    candidate_cpp,identity=render_native(compensated,values)
    with TemporaryDirectory(prefix="c2d-sallen-compensated-") as tmp:
        path,out=Path(tmp)/"owned.cir",Path(tmp)/"product"
        path.write_bytes(data)
        original=convert(path,out)
        if original["status"]!="passed":
            raise ValueError("Existing product did not pass.")
        if ((out/"circuit.cir").read_text()!=to_netlist(graph)
                or original["input_sha256"]!=sha256(data).hexdigest()):
            raise ValueError("Checked product identity differs from the ideal audit input.")
        product_js,_=render_filter((out/"Circuit.vult").read_text(),values)
        subprocess.run([str(COMPILER),"-samplerate",str(FS),"-ccode","-o","circuit","Circuit.vult"],
                       cwd=out,check=True,timeout=30,capture_output=True)
        emitted,feedback_first=direct_form_literals((out/"circuit.cpp").read_text())
        decimal_only=emulate(emitted,values,native_arithmetic=False,literal_float32=False,
                             feedback_first=feedback_first)

    # Independent full product comparison, then explicit native impulse
    # comparison of this candidate with the proxy ideal SPICE model.
    measurement=compare_filter(case.name,data.decode(),compensated)
    impulse=np.zeros(8192);impulse[0]=1.
    impulse_js,_=render_filter(compensated,impulse)
    impulse_cpp,impulse_identity=render_native(compensated,impulse)
    mapped=FS/np.pi*np.tan(np.pi*HZ/FS)
    proxy=np.array(ac_responses({"owned":data.decode()},mapped)["owned"])
    basis=np.exp(-2j*np.pi*HZ[:,None]*np.arange(len(impulse))/FS)
    if identity["generated_cpp_sha256"]!=impulse_identity["generated_cpp_sha256"]:
        raise ValueError("Native source identity changed between stimuli.")
    peak=lambda x,y:float(np.max(abs(x-y)))
    metrics={"standard_native_vs_js_v":peak(standard_cpp,standard_js),
             "compensated_native_vs_js_v":peak(candidate_cpp,candidate_js),
             "compensated_js_vs_analytic_v":peak(candidate_js,expected),
             "compensated_js_vs_product_v":peak(candidate_js,product_js),
             "product_js_vs_analytic_v":peak(product_js,expected),
             "emitted_decimal_js_vs_product_v":peak(decimal_only,product_js),
             "emitted_decimal_js_vs_analytic_v":peak(decimal_only,expected),
             "compensated_native_impulse_vs_js_v":peak(impulse_cpp,impulse_js),
             "compensated_native_vs_proxy_v_per_v":peak(basis@impulse_cpp,proxy)}
    probes={}
    for name,probe in (("a","node"),("b","node"),("out","node"),
                       ("c1","capacitor"),("c2","capacitor")):
        kernel=reduce_independent_storage(model,name,probe=probe)
        source=kernel.compensated_source()
        if name=="out":
            js,cpp=candidate_js,candidate_cpp
        else:
            js,_=render_filter(source,values)
            cpp,_=render_native(source,values)
        ref=analytic(case,values,name)
        if reverse and probe=="capacitor":
            ref=-ref
        ref_error=peak(js,ref)
        native_error=peak(cpp,js)
        probes[probe+":"+name]={"js_vs_analytic_v":ref_error,"native_vs_js_v":native_error,
                               "passed":ref_error<=1e-10 and native_error<=NATIVE_WAVEFORM_V}
    qualified=(measurement.passou and all(p["passed"] for p in probes.values())
               and abs(impulse_js[-1])<=1e-10 and abs(impulse_cpp[-1])<=1e-8
               and metrics["emitted_decimal_js_vs_product_v"]<=1e-10 and metrics["compensated_native_vs_js_v"]<=NATIVE_WAVEFORM_V
               and metrics["compensated_js_vs_analytic_v"]<=1e-10
               and metrics["compensated_native_impulse_vs_js_v"]<=NATIVE_WAVEFORM_V
               and np.allclose(basis@impulse_cpp,proxy,atol=NATIVE_VOLTAGE_ATOL,rtol=NATIVE_RTOL))
    return {"name":case.name+("-reversed" if reverse else ""),
            "input_sha256":sha256(data).hexdigest(),"metrics":metrics,
            "existing_candidate_measurement_passed":bool(measurement.passou),
            "independent_candidate_passed":bool(qualified),
            "original_js_equivalence_passed":metrics["compensated_js_vs_product_v"]<=1e-10,
            "native_identity":identity,"probes":probes,"emitted_literals":emitted,"feedback_first":feedback_first}


def run():
    rows=[]
    for case,reverse in [(s,False) for s in STRATA]+[(STRATA[0],True)]:
        try:
            rows.append(evaluate(case,reverse=reverse))
        except (ValueError,OSError,subprocess.SubprocessError,UnverifiedBlock) as exc:
            rows.append({"name":case.name+("-reversed" if reverse else ""),
                         "status":"blocked","reason":str(exc),
                         "independent_candidate_passed":False,"original_js_equivalence_passed":False})
    return {"scope":"experimental compensated ideal-feedback candidate; no export profile change",
            "status":"passed" if all(r["independent_candidate_passed"] and r["original_js_equivalence_passed"]
                                     for r in rows) else "incomplete",
            "independent_passed":sum(r["independent_candidate_passed"] for r in rows),
            "original_equivalence_passed":sum(r["original_js_equivalence_passed"] for r in rows),
            "cases":rows}


def main():
    result=run()
    print(json.dumps(result,indent=2,allow_nan=False))
    raise SystemExit(0 if result["status"]=="passed" else 1)


if __name__=="__main__":
    main()
