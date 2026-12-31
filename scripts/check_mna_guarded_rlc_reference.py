"""Reference-only long RLC tail study; preserve the existing product guard."""
from decimal import Decimal, localcontext
from hashlib import sha256
import json
import math
import re
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

from circuit2vult.vultgen.linear import LinearCircuitToVult
from scripts import check_mna_active_nonimpulse as nonimpulse
from scripts import check_mna_passive_tail_envelope as modal
from scripts import check_mna_passive_tail_holdout as holdout
from scripts import check_mna_reduction as audit
from scripts import check_mna_series_variants as rlc
from scripts.check_mna_native_render import series_nonimpulse_stimulus
from scripts.mna_waveform_receipt import waveform_sha

ROOT=Path(__file__).resolve().parents[1]
WEAK=holdout.RLC[0]
MODERATE=modal.holdout.STRATA[0]
CASES=(WEAK,MODERATE)
ORDER=rlc.ORDERS[0]
LONG_SAMPLES=524288
GUARD="Two-state coefficient or pole exceeds experimental bounds."


def literal_values(case):
    """Independent binary64 conversion of only the frozen authored SI literals."""
    scales={"":1.,"k":1e3,"m":1e-3,"u":1e-6,"n":1e-9}
    result=[]
    for literal in case.literals:
        match=re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)([kmun]?)",literal)
        if not match:
            raise ValueError("Invalid authored literal for descriptor reconciliation.")
        result.append(float(match[1])*scales[match[2]])
    return tuple(result)


def full_descriptor(case,*,declared_literals=False):
    """Stamp this authored series network only, not a reduced product."""
    r,l,c=literal_values(case) if declared_literals else (case.resistance,case.inductance,case.capacitance)
    circuit=LinearCircuitToVult()
    circuit.add_vsource("VIN","in","0")
    circuit.add_resistor("r1","in","a",r)
    circuit.add_inductor("l1","a","out",l)
    circuit.add_capacitor("c1","out","0",c)
    return circuit.build_mna()


def current_guard(case):
    data=rlc.deck(case,ORDER)
    try:
        _,checked=audit.checked_rlc_model(data)
    except ValueError as exc:
        return {"status":"guarded" if str(exc)==GUARD else "blocked","reason":str(exc)}
    nominal=full_descriptor(case)
    declared=full_descriptor(case,declared_literals=True)
    same=(checked.node_map==declared.node_map and all(
        np.array_equal(getattr(checked,k),getattr(declared,k)) for k in ("G","C","B")))
    nominal_same=(checked.node_map==nominal.node_map and all(
        np.array_equal(getattr(checked,k),getattr(nominal,k)) for k in ("G","C","B")))
    values=(case.resistance,case.inductance,case.capacitance)
    return {"status":"accepted" if same else "mismatch","declared_descriptor_matches":bool(same),
            "nominal_descriptor_matches":bool(nominal_same),
            "nominal_matrix_peak_difference":{k:float(np.max(abs(getattr(checked,k)-getattr(nominal,k))))
                                               for k in ("G","C","B")},
            "literal_vs_nominal_ulps":[abs(a-b)/math.ulp(b) for a,b in zip(literal_values(case),values,strict=True)]}


def cli_guard():
    rows=[]
    data=rlc.deck(WEAK,ORDER)
    for flag in ("--mna-audit-rlc","--mna-kernel-rlc"):
        with TemporaryDirectory(prefix="c2d-guarded-rlc-") as tmp:
            path,out=Path(tmp)/"owned.cir",Path(tmp)/"out"
            path.write_bytes(data)
            proc=subprocess.run([sys.executable,str(ROOT/"circuit2vult/circuit2vult.py"),str(path),
                                 flag,"--out",str(out)],cwd=ROOT,text=True,capture_output=True,timeout=120)
            try:
                report=json.loads(proc.stdout)
                reason=report.get("reason","")
            except ValueError:
                reason="Invalid CLI diagnostic."
            refused=proc.returncode!=0 and not out.exists() and reason==GUARD
            rows.append({"flag":flag,"status":"refused" if refused else "failed",
                         "reason":reason,"destination_exists":out.exists(),"returncode":proc.returncode})
    return rows


def decimal_dividers(case,values,precision):
    """Independent series impedance dividers at fixed sampling, no MNA reducer."""
    values=np.asarray(values,dtype=float)
    if values.ndim!=1 or not 1<=len(values)<=LONG_SAMPLES or not np.isfinite(values).all():
        raise ValueError("Invalid bounded series reference input.")
    with localcontext() as ctx:
        ctx.prec=precision
        r,l,c=(Decimal(str(v)) for v in (case.resistance,case.inductance,case.capacitance))
        k=Decimal(2*audit.FS)
        lc=l*c*k*k; rc=r*c*k
        den=lc+rc+1
        a1=(2-2*lc)/den; a2=(lc-rc+1)/den
        bcap=Decimal(1)/den; bres=rc/den
        cap=np.empty(len(values)); current=np.empty(len(values))
        x1=x2=y1=y2=i1=i2=Decimal(0)
        for n,value in enumerate(values):
            x=Decimal.from_float(float(value)) if value else Decimal(0)
            # Current is the R drop divided by R; keep it in Decimal.
            y=-a1*y1-a2*y2
            i=-a1*i1-a2*i2
            if x or x1 or x2:
                y+=bcap*(x+2*x1+x2)
                i+=(bres/r)*(x-x2)
            cap[n]=float(y);current[n]=float(i)
            x2,x1=x1,x;y2,y1=y1,y;i2,i1=i1,i
    if not np.isfinite(cap).all() or not np.isfinite(current).all():
        raise ValueError("Nonfinite Decimal impedance reference.")
    return cap,current


def evaluate(case):
    original=series_nonimpulse_stimulus()
    finite=np.pad(original,(0,modal.SAMPLES-len(original)))
    long=np.pad(original,(0,LONG_SAMPLES-len(original)))
    model=full_descriptor(case)
    full,diagnostics=nonimpulse.full_reference(model,finite)
    cap_branch,=model.capacitor_branches
    ind_branch,=model.inductor_branches
    def node(index):return full[:,index-1] if index else np.zeros(len(finite))
    independent={
        "node:out":node(model.node_map["out"]),
        "capacitor:c1":node(cap_branch.positive)-node(cap_branch.negative),
        "inductor:l1":full[:,ind_branch.row],
    }
    lo_c,lo_i=decimal_dividers(case,long,64)
    hi_c,hi_i=decimal_dividers(case,long,96)
    low={"node:out":lo_c,"capacitor:c1":lo_c,"inductor:l1":lo_i}
    high={"node:out":hi_c,"capacitor:c1":hi_c,"inductor:l1":hi_i}
    continuous,poles=modal.rlc_poles(case)
    probes={}
    for name,ref in independent.items():
        current=name.startswith("inductor:")
        unit="A/V" if current else "V/V"
        estimate=modal.modal_witness(ref,poles,unit=unit)
        convergence=float(np.max(abs(low[name]-high[name])))
        prefix=high[name][:len(ref)]
        allowance=(1e-14 if current else 1e-12)+1e-8*abs(ref)
        ratio=float(np.max(abs(prefix-ref)/allowance))
        predictions=[]
        for pred in estimate["predictions"]:
            threshold=pred["threshold"]
            tail=high[name][modal.START:]
            above=np.flatnonzero(abs(tail)>threshold)
            tolerant=np.flatnonzero(abs(tail)>threshold+(1e-14 if current else 1e-12)+1e-8*abs(tail))
            last=None if not len(above) else modal.START+int(above[-1])
            last_tol=None if not len(tolerant) else modal.START+int(tolerant[-1])
            first=pred["estimated_first_quiet_index"]
            inside=first is not None and first<len(long)
            consistent=(last_tol is None or last_tol<first) if inside else None
            predictions.append({"threshold":threshold,"estimated_first_quiet_index":first,
                                "last_above_long_reference":last,"last_above_with_allowance":last_tol,
                                "estimate_within_long_capture":inside,"consistent_with_long_capture":consistent})
        okay=(estimate["passed"] and convergence<=(1e-16 if current else 1e-14)
              and ratio<=1. and all(p["consistent_with_long_capture"] is True for p in predictions))
        probes[name]={"unit":unit,"modal":estimate,"decimal_convergence_peak":convergence,
                      "decimal64_sha256":waveform_sha(low[name]),"decimal96_sha256":waveform_sha(high[name]),
                      "independent_prefix_peak":float(np.max(abs(prefix-ref))),"independent_prefix_ratio":ratio,
                      "long_reference_terminal":float(high[name][-1]),"predictions":predictions,"passed":bool(okay)}
    return {"name":case.name,"status":"measured" if all(p["passed"] for p in probes.values()) else "incomplete",
            "continuous_poles":[[float(p.real),float(p.imag)] for p in continuous],
            "discrete_poles":[[float(p.real),float(p.imag)] for p in poles],
            "short_input_sha256":waveform_sha(finite),"long_input_sha256":waveform_sha(long),
            "reference_diagnostics":diagnostics,"probes":probes}


def run():
    guard=current_guard(WEAK)
    control=current_guard(MODERATE)
    cli=cli_guard()
    rows=[]
    for case in CASES:
        try:
            rows.append(evaluate(case))
        except (ValueError,RuntimeError,np.linalg.LinAlgError) as exc:
            rows.append({"name":case.name,"status":"blocked","reason":str(exc)})
    status=("measured" if guard["status"]=="guarded" and control["status"]=="accepted"
            and all(row["status"]=="refused" for row in cli)
            and all(row["status"]=="measured" for row in rows) else "incomplete")
    return {"scope":"reference-only guarded RLC tails; no reduced kernel or qualification expansion",
            "population":len(rows),"status":status,"checked_weak":guard,"checked_control":control,
            "cli_refusals":cli,"short_samples":modal.SAMPLES,"long_samples":LONG_SAMPLES,"cases":rows}


def main():
    result=run()
    print(json.dumps(result,indent=2,allow_nan=False))
    raise SystemExit(0 if result["status"]=="measured" else 1)


if __name__=="__main__":
    main()
