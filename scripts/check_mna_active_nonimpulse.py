"""Nonimpulse active MNA ordered pair audit against unreduced trapezoidal solve."""
from hashlib import sha256
import json
import subprocess

import numpy as np

from circuit2vult.vultgen.linear_two_word import two_word_source
from scripts import check_mna_active_conservation as active
from scripts import check_mna_reduction as audit
from scripts.check_mna_native_render import series_nonimpulse_stimulus
from scripts.mna_waveform_receipt import peak_witness,waveform_sha


def full_reference(model,u):
    """Original full DAE, no independent-storage elimination or basis."""
    u=np.asarray(u,dtype=float)
    n=model.G.shape[0]
    if (u.ndim!=1 or not 1<=len(u)<=65536 or not np.isfinite(u).all()
            or n<1 or model.G.shape!=(n,n) or model.C.shape!=(n,n) or model.B.shape!=(n,1)
            or not all(np.isfinite(m).all() for m in (model.G,model.C,model.B))):
        raise ValueError("Invalid bounded unreduced MNA reference input.")
    # Wider residual/state arithmetic for a reference, not a native output.
    # Binary64 alone failed the fixed guard in three finite cases.
    if np.finfo(np.longdouble).eps>=np.finfo(float).eps:
        raise ValueError("Unreduced reference requires wider-than-binary64 residual arithmetic.")
    g,c,b=(np.asarray(x,dtype=np.longdouble) for x in (model.G,model.C,model.B[:,0]))
    left=2*audit.FS*c+g
    right=2*audit.FS*c-g
    # Algebraic rows have no derivative: enforce the instantaneous
    # original constraint, rather than propagating alternating roundoff.
    algebraic=np.all(c==0.,axis=1)
    row_max=np.max(abs(left),axis=1)
    if np.any(row_max<=0.) or not np.isfinite(row_max).all():
        raise ValueError("Invalid full MNA row scale.")
    row=1./row_max
    row_scaled=row[:,None]*left
    col_max=np.max(abs(row_scaled),axis=0)
    if np.any(col_max<=0.) or not np.isfinite(col_max).all():
        raise ValueError("Invalid full MNA column scale.")
    col=1./col_max
    scaled=np.asarray(row_scaled*col[None,:],dtype=float)
    condition=float(np.linalg.cond(scaled))
    if not np.isfinite(condition) or condition>1e10:
        raise ValueError("Full MNA trapezoidal solve is ill-conditioned.")
    # Solve the complete original system each sample rather than precomputing
    # a transition matrix: the latter failed the unscaled residual guard in
    # three finite cases. No reduced state or probe enters this solve.
    def solve(rhs):
        # Normalize the RHS magnitude before the binary64 pivoted solve so
        # the long zero tail does not underflow during conversion.
        scaled_rhs=row*rhs
        magnitude=np.max(abs(scaled_rhs))
        if not magnitude:
            return np.zeros(len(b),dtype=np.longdouble)
        return col*magnitude*np.linalg.solve(scaled,np.asarray(scaled_rhs/magnitude,dtype=float))

    state=np.zeros(len(b),dtype=np.longdouble)
    prev=0.
    output=[]
    worst=0.
    limit=64*np.finfo(float).eps
    for sample in u:
        rhs=right@state+b*(sample+prev)
        rhs[algebraic]=b[algebraic]*sample
        next_state=solve(rhs)
        # One fixed refinement correction from wider original equations.
        correction=rhs-left@next_state
        next_state+=solve(correction)
        residual=abs(left@next_state-rhs)
        # Normalize against the constituent terms, not just the possibly
        # cancellation-dominated assembled right-hand side.
        denominator=abs(left)@abs(next_state)+abs(right)@abs(state)+abs(b)*abs(sample+prev)
        denominator[algebraic]=(abs(left)@abs(next_state))[algebraic]+abs(b[algebraic]*sample)
        rel=np.divide(residual,denominator,out=np.where(residual==0.,0.,np.inf),where=denominator>0.)
        if not np.isfinite(next_state).all() or not np.isfinite(rel).all() or np.max(rel)>limit:
            raise ValueError("Unreduced MNA original equation residual exceeded bound.")
        worst=max(worst,float(np.max(rel)))
        output.append(next_state)
        state=next_state
        prev=sample
    return np.asarray(output,dtype=float),{"scaled_condition":condition,"componentwise_backward_error":worst,"limit":float(limit),
                                           "reference_mantissa_bits":int(np.finfo(np.longdouble).nmant+1)}



def ratio_witness(actual,reference,*,unit,atol,rtol):
    """Peak normalized error, separate from the maximum absolute error."""
    actual=np.asarray(actual,dtype=float)
    reference=np.asarray(reference,dtype=float)
    if actual.shape!=reference.shape or actual.ndim!=1 or not len(actual):
        raise ValueError("Incompatible nonimpulse reference witness.")
    ratio=abs(actual-reference)/(atol+rtol*abs(reference))
    if not np.isfinite(ratio).all():
        raise ValueError("Nonfinite nonimpulse reference ratio.")
    i=int(np.argmax(ratio))
    return {"unit":unit,"samples":len(actual),"index":i,"actual":float(actual[i]),
            "reference":float(reference[i]),"peak_ratio":float(ratio[i]),
            "actual_sha256":waveform_sha(actual),"reference_sha256":waveform_sha(reference)}


def evaluate(case, *, values=None, prefix_samples=None, retain=None):
    model=active.build(case)
    u=series_nonimpulse_stimulus() if values is None else np.asarray(values,dtype=float)
    if prefix_samples is not None and (type(prefix_samples) is not int or not 1<=prefix_samples<len(u)):
        raise ValueError("Invalid nonimpulse diagnostic prefix.")
    full,diagnostics=full_reference(model,u)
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
        kernel=audit.reduce_independent_storage(model,name,probe=kind,equilibrate=True)
        source=two_word_source(kernel,ordered=True)
        ordinary_source=kernel.source()
        old,old_id=audit.render_filter(ordinary_source,u)
        js,js_id=audit.render_filter(source,u)
        cpp_decimal,identity=audit.render_native(source,u)
        native=cpp_decimal.astype(np.float32).astype(float)
        old_ref=peak_witness(old,ref,unit=unit)
        new_ref=peak_witness(js,ref,unit=unit)
        delta=peak_witness(js,native,unit=unit)
        floor=peak_witness(js,js.astype(np.float32).astype(float),unit=unit)
        limit=audit.NATIVE_WAVEFORM_A if current else audit.NATIVE_WAVEFORM_V
        atol=audit.CURRENT_ATOL if current else audit.ATOL
        ordinary_ratio=ratio_witness(old,ref,unit=unit,atol=atol,rtol=audit.RTOL)
        ordered_ratio=ratio_witness(js,ref,unit=unit,atol=atol,rtol=audit.RTOL)
        ordinary_ok=bool(np.allclose(old,ref,atol=atol,rtol=audit.RTOL) and abs(old[-1])<=1e-10)
        js_ok=bool(np.allclose(js,ref,atol=atol,rtol=audit.RTOL) and abs(js[-1])<=1e-10)
        native_ok=bool(delta["peak_abs"]<=limit and abs(native[-1])<=1e-8)
        if retain is not None:
            retain[label]={"reference":ref,"ordinary":old,"ordered":js,"native":native}
        probes[label]={"unit":unit,"ordinary_js_sha256":old_id,"ordered_js_sha256":js_id,
                       "native_identity":identity,"source_sha256":sha256(source.encode()).hexdigest(),
                       "ordinary_source_sha256":sha256(ordinary_source.encode()).hexdigest(),
                       "ordinary_reference_ratio":ordinary_ratio,"ordered_reference_ratio":ordered_ratio,
                       "ordinary_reference":old_ref,"ordered_reference":new_ref,"native_waveform":delta,"float32_floor":floor,
                       "native_limit":limit,"ordinary_terminal":float(old[-1]),"ordered_terminal":float(js[-1]),
                       "native_terminal":float(native[-1]),"ordinary_passed":ordinary_ok,"js_passed":js_ok,"native_passed":native_ok}
        if prefix_samples is not None:
            probes[label]["diagnostic_prefix"]={
                "samples":prefix_samples,"reference_sha256":waveform_sha(ref[:prefix_samples]),
                "ordinary_js_sha256":waveform_sha(old[:prefix_samples]),
                "ordered_js_sha256":waveform_sha(js[:prefix_samples]),
                "native_sha256":waveform_sha(native[:prefix_samples]),
                "reference_terminal":float(ref[prefix_samples-1]),
            }
            probes[label]["diagnostic_reference_terminal"]=float(ref[-1])
    report={"name":case.name,"status":"passed" if all(p["ordinary_passed"] and p["js_passed"] and p["native_passed"] for p in probes.values()) else "incomplete",
            "input_sha256":waveform_sha(u),"netlist_sha256":sha256(active.reference_deck(case).encode()).hexdigest(),
            "samples":len(u),"rate":audit.FS,"reference_diagnostics":diagnostics,"probes":probes}
    if prefix_samples is not None:
        report["diagnostic_input_prefix_sha256"]=waveform_sha(u[:prefix_samples])
    return report


def run():
    results=[]
    for case in active.POPULATION:
        try:results.append(evaluate(case))
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            results.append({"name":case.name,"status":"blocked","reason":str(exc)})
    return {"scope":"fixed active nonimpulse, unreduced trapezoidal MNA reference; no product scope",
            "population":len(results),"status":"passed" if all(r["status"]=="passed" for r in results) else "incomplete","cases":results}


def main():
    report=run()
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="passed" else 1)


if __name__=="__main__":
    main()
