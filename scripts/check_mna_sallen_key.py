"""Separate frozen ideal Sallen-Key MNA audit and non-impulse qualification."""

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from circuit2dsp.circuit_graph import to_netlist
from circuit2dsp.kicad_spice import read_uploaded_netlist
from circuit2dsp.second_order import sallen_key_terms
from circuit2vult.automatic import convert
from circuit2vult.validate import UnverifiedBlock
from circuit2vult.vultgen.linear import LinearCircuitToVult
from circuit2vult.vultgen.linear_kernel import reduce_independent_storage
from scripts.check_mna_native_render import render_native,series_nonimpulse_stimulus
from scripts.check_mna_reduction import _compare_product,FS,NATIVE_WAVEFORM_V
from scripts.report_rc_fidelity import render_filter

SCOPE="offline ideal unity-gain Sallen-Key only; exact nullor vs existing high-gain SPICE proxy"
JS_LIMIT=1e-10


@dataclass(frozen=True)
class Stratum:
    name: str
    r1: float
    r2: float
    c1: float
    c2: float
    literals: tuple


STRATA=(
    Stratum("reference",10000.,10000.,20e-9,5e-9,("10k","10k","20n","5n")),
    Stratum("asymmetric",4700.,22000.,47e-9,10e-9,("4.7k","22k","47n","10n")),
    Stratum("low_corner",47000.,47000.,100e-9,22e-9,("47k","47k","100n","22n")),
    Stratum("high_corner",2200.,4700.,4.7e-9,2.2e-9,("2.2k","4.7k","4.7n","2.2n")),
)
SLOW=Stratum("near_static",1e7,1e7,20e-9,5e-9,("10meg","10meg","20n","5n"))


def deck(case, *, reverse=False, broken=False):
    parts=[("R1","in","a",case.literals[0]),("R2","a","b",case.literals[1]),
           ("C1","a","out",case.literals[2]),("C2","b","0",case.literals[3])]
    if reverse:
        parts=[(name,b,a,value) for name,a,b,value in reversed(parts)]
    lines=[" ".join(part) for part in parts]
    lines.append("O1 out b out" if broken else "O1 out out b")
    return (".netlist\n"+"\n".join(lines)+"\n.end\n").encode()


def checked_model(data):
    if len(data)>65536:
        raise ValueError("Use a bounded plain text Sallen-Key deck.")
    graph=read_uploaded_netlist(data)
    sallen_key_terms(graph)  # exact existing unity-gain topology
    circuit=LinearCircuitToVult()
    circuit.add_vsource("VIN","in","0")
    for part in graph["components"]:
        nodes=[pin["node"] for pin in part["pins"]]
        if part["kind"]=="o":
            circuit.add_ideal_opamp_constraint(part["id"],*nodes)
        else:
            {"r":circuit.add_resistor,"c":circuit.add_capacitor}[part["kind"]](
                part["id"],*nodes,part["value"])
    model=circuit.build_mna()
    reduce_independent_storage(model,"out")
    return graph,model


def analytic(case,values,probe="out"):
    k=2*FS
    a=(case.r1*case.r2*case.c1*case.c2*k*k*np.array([1.,-2.,1.])
       +(case.r1+case.r2)*case.c2*k*np.array([1.,0.,-1.])+np.array([1.,2.,1.]))
    one=np.array([1.,2.,1.])
    difference=case.r2*case.c2*k*np.array([1.,0.,-1.])
    numerator={"out":one,"b":one,"a":one+difference,"c1":difference,"c2":one}[probe]
    b=numerator/a[0]
    a=a/a[0]
    x=np.pad(values,(2,0));y=np.zeros(len(x))
    for i in range(2,len(y)):
        y[i]=b@x[i-2:i+1][::-1]-a[1]*y[i-1]-a[2]*y[i-2]
    return y[2:]


def audit_case(case,*,reverse=False):
    data=deck(case,reverse=reverse)
    row={"name":case.name+("-reversed" if reverse else ""),
         "values":list(case.literals),"input_sha256":sha256(data).hexdigest()}
    try:
        graph,model=checked_model(data)
        with TemporaryDirectory(prefix="c2d-sallen-key-") as tmp:
            folder=Path(tmp);path=folder/"input.cir";out=folder/"product"
            path.write_bytes(data)
            report=convert(path,out)
            if report["status"]!="passed":
                row.update(status="blocked",reason="Existing checked product did not pass.")
                return row
            if ((out/"circuit.cir").read_text()!=to_netlist(graph) or
                    report["input_sha256"]!=row["input_sha256"]):
                raise ValueError("Checked product identity differs from the ideal audit input.")
            product=(out/"Circuit.vult").read_text()
        row["impulse_audit"]=_compare_product(data,graph,model,product,native_float=True,
                                                scope_override=SCOPE)
        candidate=reduce_independent_storage(model,"out").source()
        values=series_nonimpulse_stimulus()
        original_js,_=render_filter(product,values)
        candidate_js,_=render_filter(candidate,values)
        original_cpp,_=render_native(product,values)
        candidate_cpp,_=render_native(candidate,values)
        expected=analytic(case,values)
        peak=lambda a,b:float(np.max(abs(a-b)))
        metrics={"candidate_js_vs_reference_v":peak(candidate_js,expected),
                 "candidate_js_vs_product_v":peak(candidate_js,original_js),
                 "candidate_native_vs_js_v":peak(candidate_cpp,candidate_js),
                 "product_native_vs_js_v":peak(original_cpp,original_js)}
        row["metrics"]=metrics
        row["candidate_nonimpulse_passed"]=(metrics["candidate_js_vs_reference_v"]<=JS_LIMIT
                                           and metrics["candidate_js_vs_product_v"]<=JS_LIMIT
                                           and metrics["candidate_native_vs_js_v"]<=NATIVE_WAVEFORM_V)
        row["product_nonimpulse_passed"]=metrics["product_native_vs_js_v"]<=NATIVE_WAVEFORM_V
        row["status"]="passed" if (row["impulse_audit"]["status"]=="passed"
                                   and row["candidate_nonimpulse_passed"]
                                   and row["product_nonimpulse_passed"]) else "failed"
    except (ValueError,OSError,UnverifiedBlock,subprocess.SubprocessError) as exc:
        row.update(status="blocked",reason=str(exc))
    return row


def controls():
    """Record both experimental scope and existing product gate for rejected controls."""
    data=deck(STRATA[0],broken=True)
    try:
        checked_model(data)
    except ValueError as exc:
        feedback={"name":"positive_feedback","status":"guarded" if
                  "Use an ideal unity-gain follower" in str(exc) else "blocked",
                  "reason":str(exc),"input_sha256":sha256(data).hexdigest()}
    else:
        feedback={"name":"positive_feedback","status":"failed","reason":"expected control accepted"}
    data=deck(SLOW)
    slow={"name":"near_static","input_sha256":sha256(data).hexdigest()}
    try:
        checked_model(data)
    except ValueError as exc:
        slow.update(status="guarded" if "pole exceeds experimental bounds" in str(exc) else "blocked",
                    experimental_guard="rejected",reason=str(exc))
    else:
        # Do not reinterpret a passing experimental pole check as a
        # successful rejection. The existing product comparison must
        # independently refuse the actual unsettled impulse.
        slow["experimental_guard"]="accepted"
        with TemporaryDirectory(prefix="c2d-sallen-control-") as tmp:
            path,out=Path(tmp)/"slow.cir",Path(tmp)/"out"
            path.write_bytes(data)
            try:
                convert(path,out)
            except UnverifiedBlock as exc:
                slow.update(status="guarded" if "measurable tail" in str(exc) and not out.exists()
                            else "blocked",reason=str(exc),destination_exists=out.exists())
            except (ValueError,OSError,subprocess.SubprocessError) as exc:
                slow.update(status="blocked",reason=str(exc),destination_exists=out.exists())
            else:
                slow.update(status="failed",reason="near-static product unexpectedly returned",
                            destination_exists=out.exists())
    return [feedback,slow]


def run():
    rows=[audit_case(case) for case in STRATA]+[audit_case(STRATA[0],reverse=True)]
    rejected=controls()
    complete=all(row["status"]=="passed" for row in rows) and all(row["status"]=="guarded" for row in rejected)
    return {"scope":SCOPE,"status":"passed" if complete else "incomplete",
            "cases":rows,"controls":rejected,"population":len(rows),"limits":{"js_v":JS_LIMIT,"native_v":NATIVE_WAVEFORM_V}}


def main():
    result=run()
    print(json.dumps(result,indent=2,allow_nan=False))
    raise SystemExit(0 if result["status"]=="passed" else 1)


if __name__=="__main__":
    main()
