"""Independent modal tail estimates for fixed passive RC/RLC diagnostics."""
import cmath
import json
import math

import numpy as np

from scripts import check_mna_active_conservation as active
from scripts import check_mna_active_nonimpulse as nonimpulse
from scripts import check_mna_ordered_rc as rc
from scripts import check_mna_ordered_series_holdout as holdout
from scripts import check_mna_reduction as audit
from scripts import check_mna_series_variants as rlc
from scripts.check_mna_native_render import series_nonimpulse_stimulus
from scripts.mna_waveform_receipt import waveform_sha

START=2048
SAMPLES=16384
LIMITS=(1e-10,1e-8)
MAX_ESTIMATE=1048576
RC=tuple(case for case in rc.POPULATION if case.name in {
    "grounded","grounded_asym","floating_reverse","mixed","mixed_reverse"})
RLC=tuple((case,order) for case in holdout.STRATA if case.name in {
    "weakly_damped","slow_loaded"} for order in rlc.ORDERS[:2])+((holdout.STRATA[0],rlc.ORDERS[0]),)
CRITICAL=rlc.Stratum("critical_estimator_guard",200.,.01,1e-6,("200","10m","1u"))


def discrete_poles(continuous):
    if len(continuous)!=2 or any(not math.isfinite(p.real) or not math.isfinite(p.imag)
                                 or p.real>=0 for p in continuous):
        raise ValueError("Modal estimator requires two finite decaying continuous poles.")
    if abs(continuous[0]-continuous[1])<=1e-8*max(1.,*(abs(p) for p in continuous)):
        raise ValueError("Near-repeated continuous poles require a different estimator.")
    poles=tuple((2*audit.FS+p)/(2*audit.FS-p) for p in continuous)
    if any(not 0<abs(p)<1 for p in poles):
        raise ValueError("Modal estimator requires finite distinct stable discrete poles.")
    if abs(poles[0]-poles[1])<=1e-8:
        raise ValueError("Near-repeated discrete poles require a different estimator.")
    return poles


def rc_poles(case):
    """Stamp the physical RC nodal matrices with the input grounded."""
    names=sorted({n for p in case.parts for n in p.nodes if n not in ("0","in")})
    if len(names)!=2:
        raise ValueError("RC estimator requires two independent internal nodes.")
    g=np.zeros((2,2)); c=np.zeros((2,2))
    for part in case.parts:
        if part.kind=="V":
            continue
        if part.kind not in ("R","C") or not math.isfinite(part.value) or part.value<=0:
            raise ValueError("RC estimator requires finite positive resistors and capacitors.")
        signed=np.array([float(part.nodes[0]==n)-float(part.nodes[1]==n) for n in names])
        if part.kind=="R":
            g+=np.outer(signed,signed)/part.value
        else:
            c+=np.outer(signed,signed)*part.value
    try:
        ch=np.linalg.cholesky(c)
        left=np.linalg.solve(ch,g)
        physical=np.linalg.solve(ch,left.T).T
        if not np.allclose(physical,physical.T,rtol=1e-12,atol=1e-12):
            raise ValueError("RC physical nodal matrices are inconsistent.")
        continuous=tuple(complex(-v) for v in np.linalg.eigvalsh((physical+physical.T)/2.))
    except np.linalg.LinAlgError as exc:
        raise ValueError("RC estimator requires two independent capacitor states.") from exc
    return continuous,discrete_poles(continuous)


def rlc_poles(case):
    r,l,c=case.resistance,case.inductance,case.capacitance
    if not all(math.isfinite(v) and v>0 for v in (r,l,c)):
        raise ValueError("RLC estimator requires finite positive values.")
    damping=r/(2*l)
    root=cmath.sqrt(damping*damping-1/(l*c))
    # Use the root of larger magnitude and Vieta for the other root to
    # avoid cancellation in the overdamped real-pole case.
    first=-damping-root
    second=(1/(l*c))/first
    continuous=(complex(first),complex(second))
    return continuous,discrete_poles(continuous)


def first_quiet(coefficients,poles,limit):
    magnitude=tuple(abs(v) for v in coefficients)
    radii=tuple(abs(p) for p in poles)
    def envelope(n):
        return sum(a*r**n for a,r in zip(magnitude,radii,strict=True))
    if envelope(0)<=limit:
        return START
    if envelope(MAX_ESTIMATE)>limit:
        return None
    lo,hi=0,MAX_ESTIMATE
    while hi-lo>1:
        mid=(lo+hi)//2
        if envelope(mid)<=limit:
            hi=mid
        else:
            lo=mid
    return START+hi


def modal_witness(reference,poles,*,unit):
    if (len(poles)!=2 or any(not math.isfinite(p.real) or not math.isfinite(p.imag)
                             or not 0<abs(p)<1 for p in poles) or abs(poles[0]-poles[1])<=1e-8):
        raise ValueError("Modal witness requires distinct stable finite discrete poles.")
    ref=np.asarray(reference,dtype=float)
    if ref.shape!=(SAMPLES,) or not np.isfinite(ref).all():
        raise ValueError("Modal estimator requires the fixed finite long reference.")
    tail=ref[START:]
    a=(tail[1]-poles[1]*tail[0])/(poles[0]-poles[1])
    b=tail[0]-a
    n=np.arange(len(tail))
    p,q=poles
    predicted=a*p**n+b*q**n
    envelope=abs(a)*abs(p)**n+abs(b)*abs(q)**n
    if not np.isfinite(predicted).all() or not np.isfinite(envelope).all():
        raise ValueError("Nonfinite modal estimate.")
    allowance=(1e-14 if unit=="A/V" else 1e-12)+1e-8*abs(tail)
    # Complex conjugate roundoff is included in the same physical-unit error.
    error=abs(predicted-tail)
    excess=np.maximum(abs(tail)-envelope,0.)
    predictions=[]
    for limit in LIMITS:
        first=first_quiet((a,b),poles,limit)
        above=np.flatnonzero(abs(tail)>limit)
        above_with_allowance=np.flatnonzero(abs(tail)>limit+allowance)
        last=None if not len(above) else START+int(above[-1])
        last_tol=None if not len(above_with_allowance) else START+int(above_with_allowance[-1])
        in_capture=first is not None and first<SAMPLES
        consistent=not in_capture or last_tol is None or last_tol<first
        predictions.append({"threshold":limit,"estimated_first_quiet_index":first,
                            "finite_last_above_index":last,"finite_last_above_with_allowance":last_tol,
                            "estimate_within_capture":in_capture,"consistent_with_capture":bool(consistent)})
    okay=bool(np.all(error<=allowance) and np.all(excess<=allowance)
              and all(row["consistent_with_capture"] for row in predictions))
    return {"unit":unit,"reference_sha256":waveform_sha(ref),
            "fit_samples":[float(tail[0]),float(tail[1])],
            "residues":[[float(v.real),float(v.imag)] for v in (a,b)],
            "reference_terminal_original":float(ref[4095]),"reference_terminal_extended":float(ref[-1]),
            "prediction_peak_abs":float(np.max(error)),"prediction_peak_ratio":float(np.max(error/allowance)),
            "envelope_peak_excess":float(np.max(excess)),"envelope_excess_ratio":float(np.max(excess/allowance)),
            "predictions":predictions,"passed":okay}


def measure(case,model,poles,*,series=False):
    continuous,discrete=poles
    original=series_nonimpulse_stimulus()
    if original.shape!=(4096,) or not np.isfinite(original).all():
        raise ValueError("Original passive tail stimulus differs.")
    u=np.pad(original,(0,SAMPLES-4096))
    if u[START:].any():
        raise ValueError("Original zero-input tail changed.")
    full,diagnostics=nonimpulse.full_reference(model,u)
    def node(index):return full[:,index-1] if index else np.zeros(len(u))
    targets={"node:"+name:(node(index),"V/V") for name,index in model.node_map.items()
             if name not in ("0","GND","in") and (not series or name=="out")}
    targets.update({"capacitor:"+b.name:(node(b.positive)-node(b.negative),"V/V") for b in model.capacitor_branches})
    if series:
        targets.update({"inductor:"+b.name:(full[:,b.row],"A/V") for b in model.inductor_branches})
    else:
        targets.update({"voltage_branch:"+b.name:(full[:,b.row],"A/V") for b in model.voltage_branches})
    if len(targets)!=(3 if series else 5):
        raise ValueError("Unexpected passive modal observation population.")
    results={name:modal_witness(ref,discrete,unit=unit) for name,(ref,unit) in targets.items()}
    return {"name":case.name,"status":"measured" if all(p["passed"] for p in results.values()) else "incomplete",
            "continuous_poles":[[float(p.real),float(p.imag)] for p in continuous],
            "discrete_poles":[[float(p.real),float(p.imag)] for p in discrete],
            "input_sha256":waveform_sha(u),"reference_diagnostics":diagnostics,"probes":results}


def series_case(stratum,order):
    # Only for naming and reference-model identity; poles come from the
    # independently specified physical R, L, C values.
    values={"R":stratum.resistance,"L":stratum.inductance,"C":stratum.capacitance}
    nodes=("in","a","out","0")
    return active.Case(stratum.name+"-"+"".join(order),(active.VIN,*(active.Part(
        kind+"1",kind,(nodes[i],nodes[i+1]),values[kind]) for i,kind in enumerate(order))))


def guard_controls():
    rows=[]
    for name,call in (("parallel_dependent",lambda:rc_poles(rc.CONTROL)),
                      ("critical_estimator_guard",lambda:rlc_poles(CRITICAL))):
        try:
            call()
        except ValueError as exc:
            rows.append({"name":name,"status":"guarded","reason":str(exc)})
        else:
            rows.append({"name":name,"status":"failed"})
    return rows


def run():
    rows=[]
    for case in RC:
        try:
            rows.append(measure(case,active.build(case),rc_poles(case)))
        except (ValueError,RuntimeError,np.linalg.LinAlgError) as exc:
            rows.append({"name":case.name,"status":"blocked","reason":str(exc)})
    for stratum,order in RLC:
        case=series_case(stratum,order)
        try:
            _,model=audit.checked_rlc_model(rlc.deck(stratum,order))
            rows.append(measure(case,model,rlc_poles(stratum),series=True))
        except (ValueError,RuntimeError,np.linalg.LinAlgError) as exc:
            rows.append({"name":case.name,"status":"blocked","reason":str(exc)})
    guards=guard_controls()
    return {"scope":"independent passive modal tail estimate; no interval certificate or gate change",
            "original_samples":4096,"diagnostic_samples":SAMPLES,"tail_start":START,"population":len(rows),
            "status":"measured" if len(rows)==10 and all(row["status"]=="measured" for row in rows)
            and all(row["status"]=="guarded" for row in guards) else "incomplete","cases":rows,"controls":guards}


def main():
    report=run()
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="measured" else 1)


if __name__=="__main__":
    main()
