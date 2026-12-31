"""Diagnose existing guarded high-Q tails without widening the product gate."""
from decimal import Decimal,ROUND_CEILING,localcontext
from hashlib import sha256
import json
import subprocess

import numpy as np

from circuit2dsp.kicad_spice import read_uploaded_netlist
from circuit2dsp.second_order import second_order_model
from circuit2dsp.sallen_precision import experimental_two_word_sallen_source
from circuit2vult.validate import MAX_AC_IMPULSE_SAMPLES,AC_IMPULSE_TAIL_WINDOW,AC_IMPULSE_TAIL_LIMIT,measured_ac_impulse
from scripts import check_sallen_ordered_holdout as holdout
from scripts import check_sallen_product_migration as migration
from scripts.check_mna_sallen_key import deck
from scripts.check_mna_native_render import render_native
from scripts.report_rc_fidelity import render_filter

LONG_SAMPLES=524288
NAMES=("slow_high_q","extreme_fast_weak_damping","extreme_slow_corner")


def pole_envelope(case,precision=96):
    """High-precision algebraic estimate for a distinct conjugate pole pair."""
    with localcontext() as ctx:
        ctx.prec=precision
        r1,r2,c1,c2=(Decimal(str(v)) for v in (case.r1,case.r2,case.c1,case.c2))
        k=Decimal(96000)
        p=(r1+r2)*c2*k
        q=r1*r2*c1*c2*k*k
        d=1+p+q
        b=1/d
        a1=(2-2*q)/d
        a2=(1-p+q)/d
        disc=4*a2-a1*a1
        if not 0<a2<1 or disc<=0:
            raise ValueError("Diagnostic requires stable distinct complex conjugate poles.")
        radius=a2.sqrt()
        real=-a1/2
        imag=disc.sqrt()/2
        h1=2*b-a1*b
        h2=b-a1*h1-a2*b
        re=h1/2
        im=(h1*real-h2)/(2*imag)
        envelope=2*(re*re+im*im).sqrt()
        limit=Decimal(str(AC_IMPULSE_TAIL_LIMIT))
        if envelope<=limit:
            first=1
        else:
            first=1+int(((limit/envelope).ln()/radius.ln()).to_integral_value(rounding=ROUND_CEILING))
        return {"radius":str(radius),"coefficient_bound":str(envelope),
                "estimated_first_index":first,"estimated_window_end_exclusive":first+AC_IMPULSE_TAIL_WINDOW,
                "estimate_not_interval_certificate":True}


def audit_case(case):
    data=deck(case)
    graph=read_uploaded_netlist(data)
    _,_,ordinary=second_order_model(graph)
    u=np.zeros(MAX_AC_IMPULSE_SAMPLES);u[0]=1.
    long=np.zeros(LONG_SAMPLES);long[0]=1.
    ref=migration.decimal_reference(case,long,64)
    check=migration.decimal_reference(case,long,96)
    convergence=migration.peak(ref,check)
    if convergence>1e-14:
        raise ValueError("Diagnostic Decimal reference did not converge.")
    expected=ref[:len(u)]
    above=np.flatnonzero(abs(ref)>AC_IMPULSE_TAIL_LIMIT)
    last=int(above[-1]) if len(above) else -1
    # A finite trace cannot certify later samples. Report whether a quiet
    # window exists after the last observed large sample inside this trace.
    finite_last_quiet=last+1+AC_IMPULSE_TAIL_WINDOW<=len(ref)
    try:
        ordinary_ac=measured_ac_impulse(ordinary)
        ordinary_gate={"status":"passed","samples":len(ordinary_ac[0]),"tail_peak":ordinary_ac[2]}
    except ValueError as exc:
        if "measurable tail" not in str(exc):
            raise
        ordinary_gate={"status":"guarded","reason":str(exc)}
    results={}
    for form in ("ordinary","direct","signed"):
        source=ordinary if form=="ordinary" else experimental_two_word_sallen_source(graph,form=form,ordered=True)
        js,_=render_filter(source,u)
        cpp,identity=render_native(source,u)
        cpp=cpp.astype(np.float32).astype(float)
        results[form]={"source_sha256":sha256(source.encode()).hexdigest(),"native_identity":identity,
                       "js_vs_reference":migration.peak(js,expected),"native_vs_js":migration.peak(cpp,js),
                       "js_tail":float(np.max(abs(js[-AC_IMPULSE_TAIL_WINDOW:]))),
                       "native_tail":float(np.max(abs(cpp[-AC_IMPULSE_TAIL_WINDOW:])))}
    return {"name":case.name,"ordinary_gate":ordinary_gate,"netlist_sha256":sha256(data).hexdigest(),
            "reference_convergence":convergence,"reference_tail_at_product_limit":float(np.max(abs(expected[-AC_IMPULSE_TAIL_WINDOW:]))),
            "reference_tail_long":float(np.max(abs(ref[-AC_IMPULSE_TAIL_WINDOW:]))),
            "long_last_above_index":last,"quiet_window_observed":bool(finite_last_quiet),
            "pole_envelope":pole_envelope(case),"forms":results}


def run():
    cases={case.name:case for case,_ in holdout.POPULATION}
    rows=[]
    for name in NAMES:
        try:rows.append(audit_case(cases[name]))
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as exc:
            rows.append({"name":name,"status":"blocked","reason":str(exc)})
    return {"scope":"tail diagnostic only; original maximum and limit unchanged","long_reference_samples":LONG_SAMPLES,
            "product_samples":MAX_AC_IMPULSE_SAMPLES,"tail_limit":AC_IMPULSE_TAIL_LIMIT,
            "status":"measured" if all("forms" in r for r in rows) else "incomplete","cases":rows}


def main():
    report=run()
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="measured" else 1)


if __name__=="__main__":
    main()
