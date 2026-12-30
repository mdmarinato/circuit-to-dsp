"""Predeclared series RLC permutations, parameter strata and non-impulse fidelity."""

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from circuit2vult.automatic import convert
from scripts.check_mna_native_render import render_native
from scripts.check_mna_reduction import FS, NATIVE_WAVEFORM_V
from scripts.report_rc_fidelity import render_filter


@dataclass(frozen=True)
class Stratum:
    name: str
    resistance: float
    inductance: float
    capacitance: float
    literals: tuple


# Fixed before executing the evaluation. Positive, finite passives only.
STRATA = (
    Stratum("reference", 300., .1, 100e-9, ("300", "100m", "100n")),
    Stratum("damped_low", 1000., .22, 470e-9, ("1k", "220m", "470n")),
    Stratum("higher_frequency", 220., .01, 10e-9, ("220", "10m", "10n")),
    Stratum("loaded", 680., .047, 47e-9, ("680", "47m", "47n")),
)
ORDERS = (("R","L","C"), ("L","C","R"), ("C","R","L"))
REVERSE = (("L","R","C"), ("C","L","R"), ("R","C","L"))
GUARD = Stratum("weak_damping", .001, .1, 100e-9, ("0.001", "100m", "100n"))
JS_LIMIT = 1e-10


def population():
    """Twelve distinct value/output pairs, three alternate order controls, one guard."""
    cases=[(s,order,False) for s in STRATA for order in ORDERS]
    cases.extend((STRATA[0],order,False) for order in REVERSE)
    cases.append((GUARD,ORDERS[0],True))
    return cases


def deck(case, order):
    values=dict(zip(("R","L","C"),case.literals))
    nets=("in","a","out","0")
    lines=[f"{kind}1 {nets[i]} {nets[i+1]} {values[kind]}" for i,kind in enumerate(order)]
    return (".netlist\n"+"\n".join(lines)+"\n.end\n").encode()


def stimulus():
    """Deterministic dyadic step and seeded integer noise, with zero gaps and tail."""
    values=np.zeros(4096,dtype=float)
    values[32:544]=.125
    state=0x1a2b3c4d
    for index in range(1024,2048):
        state=(1664525*state+1013904223)&0xffffffff
        values[index]=(((state>>16)&0xffff)-32768)/262144.
    return values


def reference(case, output, values):
    """Independent bilinear transfer derived from series impedance division."""
    k=2*FS
    lc=case.inductance*case.capacitance*k*k*np.array([1.,-2.,1.])
    rc=case.resistance*case.capacitance*k*np.array([1.,0.,-1.])
    one=np.array([1.,2.,1.])
    denominator=lc+rc+one
    numerator={"R":rc,"L":lc,"C":one}[output]
    a=denominator/denominator[0]
    b=numerator/denominator[0]
    y=np.zeros(len(values)+2,dtype=float)
    x=np.pad(values,(2,0))
    for i in range(2,len(y)):
        y[i]=b@x[i-2:i+1][::-1]-a[1]*y[i-1]-a[2]*y[i-2]
    return y[2:]


def run_case(case,order,guard):
    data=deck(case,order)
    label=case.name+"-"+"".join(order)
    row={"name":label,"order":"".join(order),"values":list(case.literals),
         "input_sha256":sha256(data).hexdigest(),"expected_guard":guard}
    values=stimulus()
    with TemporaryDirectory(prefix="c2d-rlc-variants-") as tmp:
        folder=Path(tmp);path=folder/"input.cir";out=folder/"candidate"
        path.write_bytes(data)
        try:
            result=convert(path,out,mna_kernel_rlc=True)
        except (ValueError,OSError,subprocess.SubprocessError) as exc:
            expected_pole=(isinstance(exc,ValueError) and
                           str(exc)=="Two-state coefficient or pole exceeds experimental bounds.")
            row.update(status="guarded" if guard and expected_pole and not out.exists() else "blocked",
                       reason=str(exc),destination_exists=out.exists())
            return row
        if result["status"]!="passed":
            row.update(status="rejected",reason="candidate CLI "+result["status"],
                       destination_exists=out.exists())
            return row
        if guard:
            row.update(status="failed",reason="expected guard accepted",destination_exists=True)
            return row
        source=(out/"Circuit.vult").read_text()
        ordinary=folder/"ordinary"
        original=convert(path,ordinary)
        if original["status"]!="passed":
            row.update(status="failed",reason="ordinary CLI failed after candidate")
            return row
        original_js,_=render_filter((ordinary/"Circuit.vult").read_text(),values)
        candidate_js,_=render_filter(source,values)
        cpp,identity=render_native(source,values)
    expected=reference(case,order[-1],values)
    peak=lambda a,b:float(np.max(abs(a-b)))
    metrics={"candidate_js_vs_reference_v":peak(candidate_js,expected),
             "candidate_js_vs_original_v":peak(candidate_js,original_js),
             "candidate_native_vs_js_v":peak(cpp,candidate_js)}
    okay=(metrics["candidate_js_vs_reference_v"]<=JS_LIMIT and
          metrics["candidate_js_vs_original_v"]<=JS_LIMIT and
          metrics["candidate_native_vs_js_v"]<=NATIVE_WAVEFORM_V)
    row.update(status="passed" if okay else "failed",
               metrics=metrics,compiler=identity["compiler"],
               candidate_source_sha256=sha256(source.encode()).hexdigest(),
               stimulus_sha256=sha256(values.astype("<f8").tobytes()).hexdigest())
    return row


def run():
    rows=[run_case(*case) for case in population()]
    counts={key:sum(row["status"]==key for row in rows)
            for key in ("passed","guarded","blocked","rejected","failed")}
    complete=counts["passed"]==15 and counts["guarded"]==1
    return {"scope":"offline predeclared varied series RLC candidate; no default change",
            "status":"passed" if complete else "incomplete","counts":counts,"cases":rows,
            "limits":{"js_v":JS_LIMIT,"native_v":NATIVE_WAVEFORM_V},
            "stimulus":{"sample_rate":FS,"length":4096,"step_v":.125,"noise_seed":"0x1a2b3c4d"},
            "population":16}


def main():
    result=run()
    print(json.dumps(result,indent=2,allow_nan=False))
    raise SystemExit(0 if result["status"]=="passed" else 1)


if __name__=="__main__":
    main()
