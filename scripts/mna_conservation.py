"""Offline Kirchhoff/constitutive consistency of recorded complex MNA probes."""
import math

import numpy as np

from scripts import check_mna_reduction as audit
from scripts.mna_frequency_receipt import complex_trace,require


def conservation(graph,receipt):
    """Check physical graph relations, distinct from independent waveform rules.

    The recorded reference is ngspice, not hardware. Input/ground are
    the known ideal 1 V AC source and 0 V, not additional measured probes.
    No circuit's product internals are inferred from its output waveform.
    """
    omega=2*np.pi*np.asarray(receipt["mapped_hz"],dtype=float)
    require(omega.shape==audit.HZ.shape and np.isfinite(omega).all(),"MNA angular grid differs.")
    probes=receipt["probes"]
    native="native_float32_limits" in receipt
    targets=("reference","js","native") if native else ("reference","js")
    zeros=np.zeros(len(omega),dtype=complex)
    ones=np.ones(len(omega),dtype=complex)

    def values(name,target):
        return complex_trace(probes[name]["frequency_points"],target+"_re_im")

    def voltage(node,target):
        if node=="0":return zeros
        if node=="in":return ones
        return values("node:"+node,target)

    def bound(name,target,current=False):
        if target=="reference":return np.zeros(len(omega))
        ref=values(name,"reference")
        if target=="native":
            return (audit.NATIVE_CURRENT_ATOL if current else audit.NATIVE_VOLTAGE_ATOL)+audit.NATIVE_RTOL*abs(ref)
        return (audit.CURRENT_ATOL if current else audit.ATOL)+audit.RTOL*abs(ref)

    def node_bound(node,target):
        return np.zeros(len(omega)) if node in ("0","in") else bound("node:"+node,target)

    def metrics(residual,limit):
        require(np.isfinite(residual).all() and np.isfinite(limit).all() and np.all(limit>=0),
                "Nonfinite MNA conservation data.")
        actual=abs(residual)
        ratio=np.divide(actual,limit,out=np.where(actual==0,0.,np.inf),where=limit>0)
        peak=float(np.max(actual));worst=float(np.max(ratio))
        return {"peak_abs":peak,"worst_ratio":worst if np.isfinite(worst) else None,
                "passed":bool(np.all(actual<=limit))}

    internal=[n for n in graph["nodes"] if n not in ("in","0")]
    reference_node={n:np.zeros(len(omega),complex) for n in internal}
    reference_scale={n:np.zeros(len(omega)) for n in internal}
    reference_relation={}
    results={}
    for target in targets:
        residual={n:np.zeros(len(omega),complex) for n in internal}
        scale={n:np.zeros(len(omega)) for n in internal}
        tolerance={n:np.zeros(len(omega)) for n in internal}
        branch_reports={}
        for part in graph["components"]:
            name,kind=part["id"],part["kind"]
            positive,negative=(pin["node"] for pin in part["pins"])
            val=part["value"]
            vdiff=voltage(positive,target)-voltage(negative,target)
            node_tol=node_bound(positive,target)+node_bound(negative,target)
            if kind=="r":
                current=vdiff/val
                current_tol=node_tol/val
            elif kind=="c":
                probe="capacitor:"+name
                branch=values(probe,target)
                current=1j*omega*val*branch
                branch_tol=bound(probe,target)
                current_tol=omega*val*branch_tol
                relation=vdiff-branch
                joint_tol=node_tol+branch_tol
            elif kind=="l":
                probe="inductor:"+name
                current=values(probe,target)
                current_tol=bound(probe,target,current=True)
                branch=1j*omega*val*current
                relation=vdiff-branch
                joint_tol=node_tol+omega*val*current_tol
            else:
                raise ValueError("Conservation supports only fixed R/L/C graphs.")
            for node,sign in ((positive,1),(negative,-1)):
                if node in residual:
                    residual[node]+=sign*current;scale[node]+=abs(current);tolerance[node]+=current_tol
            if kind in ("c","l"):
                if target=="reference":
                    reference_relation[probe]=abs(relation)
                    # Applied separately to the reference relation; no
                    # inherited product pass flag.
                    limit=audit.ATOL+audit.RTOL*(abs(voltage(positive,target))+abs(voltage(negative,target))+abs(branch))
                else:
                    limit=reference_relation[probe]+joint_tol
                branch_reports[probe]=metrics(relation,limit)
        if target=="reference":
            reference_node=residual;reference_scale=scale
        node_reports={}
        for n in internal:
            limit=(audit.CURRENT_ATOL+audit.RTOL*reference_scale[n] if target=="reference"
                   else abs(reference_node[n])+tolerance[n])
            node_reports[n]=metrics(residual[n],limit)
        results[target]={"kcl_a_per_v":node_reports,"branch_relation_v_per_v":branch_reports,
                         "passed":all(x["passed"] for x in (*node_reports.values(),*branch_reports.values()))}
    return {"schema":"complex-kcl-v1",
            "scope":"offline complex-probe conservation; independent product internals not measured",
            "reference_limits":{"kcl_absolute_a_per_v":audit.CURRENT_ATOL,"branch_absolute_v_per_v":audit.ATOL,
                                "relative":audit.RTOL},
            "status":"passed" if all(r["passed"] for r in results.values()) else "failed",
            "targets":results}



def validate_conservation(graph,receipt):
    """Require a complete recorded and independently recomputed result."""
    measured=conservation(graph,receipt)
    require(measured["status"]=="passed","MNA complex-probe conservation failed.")
    recorded=receipt.get("conservation")

    def same(a,b):
        if type(b) is dict:
            return type(a) is dict and a.keys()==b.keys() and all(same(a[k],v) for k,v in b.items())
        if type(b) is float:
            return (type(a) in (int,float) and math.isfinite(a)
                    and math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-15))
        return type(a) is type(b) and a==b

    require(same(recorded,measured),"Recorded MNA conservation report differs.")
    return measured
