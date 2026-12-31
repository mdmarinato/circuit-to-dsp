"""Attribute native series-RLC direct-form errors and check a separate MNA candidate."""

from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from circuit2vult.automatic import convert
from circuit2vult.validate import compare_filter
from circuit2vult.vultgen.linear_kernel import reduce_independent_storage
from scripts.check_mna_reduction import (
    FS,HZ,SAMPLES,NATIVE_VOLTAGE_ATOL,NATIVE_RTOL,NATIVE_WAVEFORM_V,checked_rlc_model,
)
from scripts.check_mna_native_render import render_native
from scripts.report_rc_fidelity import render_filter
from scripts.spice_decks import ac_responses

ROOT=Path(__file__).resolve().parents[1]
COMPILER=ROOT/"node_modules/.bin/vultc"
CASES=("series_rlc","series_rlc_band_pass","series_rlc_high_pass")
NUMBER=r"([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)f"


def direct_form_literals(cpp):
    """Extract the actual emitted literals; reject any changed realization."""
    y=re.search(r"^   y = \(_ctx\.state_1 \+ \("+NUMBER+r" \* x\)\);$",cpp,re.M)
    n1=re.search(r"^   next_1 = \(_ctx\.state_2(?: \+ \("+NUMBER+
                 r" \* x\))? \+ \("+NUMBER+r" \* y\)\);$",cpp,re.M)
    n2=re.search(r"^   next_2 = \(\("+NUMBER+r" \* y\) \+ \("+NUMBER+
                 r" \* x\)\);$",cpp,re.M)
    reordered=False
    if n1 is None:
        n1=re.search(r"^   next_1 = \(_ctx\.state_2 \+ \("+NUMBER+
                     r" \* y\) \+ \("+NUMBER+r" \* x\)\);$",cpp,re.M)
        reordered=True
    if not(y and n1 and n2):
        raise ValueError("Unrecognized generated direct-form arithmetic; attribution not verified.")
    b1,f1=(n1.group(2),n1.group(1)) if reordered else (n1.group(1),n1.group(2))
    return tuple(float(v) if v is not None else 0. for v in
                 (y.group(1),b1,n2.group(2),f1,n2.group(1))),reordered


def coefficients(cpp):
    literals,reordered=direct_form_literals(cpp)
    if reordered:
        raise ValueError("Unrecognized generated direct-form arithmetic; attribution not verified.")
    return literals


def emulate(literals,stimulus,*,native_arithmetic,literal_float32=True,feedback_first=False):
    """Emitted literals, with optional float32 literal and operation rounding."""
    dtype=np.float32 if native_arithmetic else float
    if native_arithmetic and not literal_float32:
        raise ValueError("Native float arithmetic requires float32 literals.")
    b0,b1,b2,feedback1,feedback2=(dtype(np.float32(v) if literal_float32 else v) for v in literals)
    s1=s2=dtype(0.)
    audio=[]
    for sample in stimulus:
        x=dtype(sample)
        y=dtype(s1+dtype(b0*x))
        if feedback_first:
            n1=dtype(dtype(s2+dtype(feedback1*y))+dtype(b1*x))
        else:
            n1=dtype(dtype(s2+dtype(b1*x))+dtype(feedback1*y))
        n2=dtype(dtype(feedback2*y)+dtype(b2*x))
        s1,s2=n1,n2
        audio.append(float(y))
    return np.asarray(audio)


def run_case(name):
    source_path=ROOT/"examples"/(name+".cir")
    data=source_path.read_bytes()
    graph,model=checked_rlc_model(data)
    deck=data.decode()
    candidate=reduce_independent_storage(model,"out").source()
    with TemporaryDirectory(prefix="c2d-mna-second-order-") as tmp:
        folder=Path(tmp)
        out=folder/"product"
        report=convert(source_path,out)
        if report["status"]!="passed":
            raise ValueError("Existing checked product export did not pass.")
        product=(out/"Circuit.vult").read_text()
        subprocess.run([str(COMPILER),"-samplerate",str(FS),"-ccode","-o","circuit","Circuit.vult"],
                       cwd=out,check=True,timeout=30,capture_output=True)
        cpp=(out/"circuit.cpp").read_bytes()
    u=np.zeros(SAMPLES);u[0]=1.
    js,_=render_filter(product,u)
    compiled,identity=render_native(product,u)
    cpp_hash=sha256(cpp).hexdigest()
    if identity["generated_cpp_sha256"]!=cpp_hash:
        raise ValueError("Native source identity changed between attribution and execution.")
    literals=coefficients(cpp.decode())
    coeff_only=emulate(literals,u,native_arithmetic=False)
    emulate_float=emulate(literals,u,native_arithmetic=True)
    if not np.allclose(emulate_float,compiled,rtol=0,atol=1e-9):
        raise ValueError("Float32 arithmetic emulation does not reproduce actual C++.")
    candidate_js,_=render_filter(candidate,u)
    candidate_cpp,candidate_identity=render_native(candidate,u)
    frequencies=FS/np.pi*np.tan(np.pi*HZ/FS)
    reference=np.array(ac_responses({"case":deck},frequencies)["case"])
    basis=np.exp(-2j*np.pi*HZ[:,None]*np.arange(SAMPLES)/FS)
    waveform=lambda a,b:float(np.max(abs(a-b)))
    # The alternate source must pass the ordinary product's full comparison
    # as well as the independent stricter native sample-level check.
    gate=compare_filter(name,deck,candidate)
    candidate_native_ok=(waveform(candidate_cpp,candidate_js)<=NATIVE_WAVEFORM_V
                         and np.allclose(basis@candidate_cpp,reference,
                                         atol=NATIVE_VOLTAGE_ATOL,rtol=NATIVE_RTOL))
    return {
        "name":name,"input_sha256":sha256(data).hexdigest(),"product_cpp_sha256":cpp_hash,
        "emitted_float_literals":literals,
        "coefficient_rounding_only_peak_v":waveform(coeff_only,js),
        "arithmetic_rounding_component_peak_v":waveform(compiled,coeff_only),
        "emulation_vs_native_peak_v":waveform(emulate_float,compiled),
        "product_native_vs_js_peak_v":waveform(compiled,js),
        "candidate_product_gate":bool(gate.passou),
        "candidate_native_gate":bool(candidate_native_ok),
        "candidate_vs_product_js_peak_v":waveform(candidate_js,js),
        "candidate_native_vs_js_peak_v":waveform(candidate_cpp,candidate_js),
        "candidate_native_vs_ngspice_peak_v_per_v":waveform(basis@candidate_cpp,reference),
        "candidate_cpp_sha256":candidate_identity["generated_cpp_sha256"],
    }


def main():
    results=[run_case(name) for name in CASES]
    passed=all(row["candidate_product_gate"] and row["candidate_native_gate"]
               and row["candidate_vs_product_js_peak_v"]<=1e-10 for row in results)
    print(json.dumps({"scope":"offline direct-form precision attribution; alternate MNA candidate, no product change",
                      "status":"passed" if passed else "incomplete","cases":results},indent=2,allow_nan=False))
    raise SystemExit(0 if passed else 1)


if __name__=="__main__":
    main()
