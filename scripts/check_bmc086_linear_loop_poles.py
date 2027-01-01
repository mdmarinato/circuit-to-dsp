"""Independent polynomial and state-space poles for the bounded ideal HP loop."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np
from numpy.polynomial import Polynomial
from scipy.optimize import linear_sum_assignment

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc086_closed_linear_loop import FRACTIONS,A

PRIOR="91eeb65304607860111c6c9026d4fede858aa6ed552720eb4f555df32bc27abf"
LIMIT=1e-5
MARGIN=1e-8


def parameters(r,f):
    zr=470000.+100000*f*(1-f)
    y0=1/470000+1/zr+(1+A)/100000
    y1=(1+A)*100e-12
    tau=2*r*.047e-6
    g=A/(1+A)
    t_out=(470000+(1+A)*100000)*10e-6/(1+A)
    k=-A*470000/(470000+(1+A)*100000)
    return zr,y0,y1,tau,g,t_out,k


def polynomial_roots(r,f):
    zr,y0,y1,tau,g,t_out,k=parameters(r,f)
    scale=1/tau
    x=Polynomial([0.,1.])
    # P(s) = Y(s)*D_HP(s) - feedback product with signed output gain.
    # x=s/scale, scaled to reduce dynamic range, denominator normalized.
    d=(Polynomial([1.,tau*scale])**4)*Polynomial([1.,t_out*scale])
    n=k*(g*tau*scale)**4*(t_out*scale)*(x**5)
    character=Polynomial([y0,y1*scale])*d+(A*f/zr)*n
    roots=(character/np.max(abs(character.coef))).roots()
    return roots,scale


def state_matrix(r,f):
    zr,y0,y1,tau,g,t_out,k=parameters(r,f)
    # State order: entry first-order LP; four HP low-pass companion states;
    # final output coupling companion. Raw output is instantaneous from states.
    def derivatives(x):
        previous=x[0];dx=np.zeros(6)
        for j in range(1,5):
            dx[j]=(previous-x[j])/tau
            previous=g*(previous-x[j])
        dx[5]=(previous-x[5])/t_out
        raw=k*(previous-x[5])
        dx[0]=-y0/y1*x[0]-(A*f/(zr*y1))*raw
        return dx
    return np.column_stack([derivatives(v)for v in np.eye(6)])


def check(r,f,*,mutant=False):
    a,scale=polynomial_roots(r,f)
    matrix=state_matrix(r,f)/scale
    if mutant:matrix[0,0]*=-1
    b=np.linalg.eigvals(matrix)
    i,j=linear_sum_assignment(abs(a[:,None]-b[None,:]))
    errors=abs(a[i]-b[j]);maxerr=float(max(errors))
    maxreal=float(max(max(a.real),max(b.real)))
    return {"scale_rad_per_s":scale,"polynomial_poles_scaled":[[z.real,z.imag]for z in a],
            "state_poles_scaled":[[z.real,z.imag]for z in b],
            "max_scaled_pair_error":maxerr,"max_scaled_real_part":maxreal,
            "stable_under_margin":maxreal< -MARGIN,"agreement_pass":maxerr<=LIMIT}


def measure():
    raw=(ROOT/"database/source-revision-audits/bmc086-diode-columns-775.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Prior graph differs")
    cases=[(i,r["segment_resistance_ohm"])for i,r in enumerate(json.loads(raw)["rows"])if r.get("pass_all")is True]
    if len(cases)!=22:raise ValueError("Supported subset differs")
    rows=[]
    for (index,r),f in itertools.product(cases,FRACTIONS):
        result=check(r,f)
        rows.append({"prior_row_index":index,"imposed_incremental_resistance_ohm":r,"resonance_fraction":f,**result,
                     "pass":result["agreement_pass"]and result["stable_under_margin"]})
    mutant=check(cases[0][1],.5,mutant=True)
    if mutant["stable_under_margin"] or mutant["agreement_pass"]:raise ValueError("Unstable entry pole mutation escaped")
    # At exactly zero feedback the four repeated HP poles are known
    # algebraically. Keep the raw expanded-polynomial numerical comparison
    # (ill-conditioned repeated roots) and a separate factored comparison.
    factored=[]
    for index,r in cases:
        zr,y0,y1,tau,g,t_out,k=parameters(r,0.)
        scale=1/tau
        a=np.array([-y0/y1/scale,-1.,-1.,-1.,-1.,-1/t_out/scale],complex)
        b=np.linalg.eigvals(state_matrix(r,0.)/scale)
        i,j=linear_sum_assignment(abs(a[:,None]-b[None,:]))
        error=float(max(abs(a[i]-b[j])))
        factored.append({"prior_row_index":index,"scaled_factored_poles":[[z.real,z.imag]for z in a],
                         "max_scaled_pair_error":error,"pass":bool(error<=LIMIT and max(a.real)< -MARGIN)})
    return {"scope":"BMC086_bounded_ideal_closed_loop_pole_check_polynomial_and_independent_state_matrix",
            "prior_graph_receipt_sha256":PRIOR,"prior_refused_bias_conditions_retained":50,"scaled_pair_limit":LIMIT,
            "scaled_stability_margin":MARGIN,"rows":rows,"passes":sum(r["pass"]for r in rows),
            "zero_feedback_factored_recheck":factored,"zero_feedback_factored_passes":sum(x["pass"]for x in factored),
            "raw_expanded_root_refusals_retained":sum(not r["agreement_pass"]for r in rows),
            "unstable_mutant":mutant,"actual_fitted_TL074_and_nonlinear_loop_stability_qualified":False,
            "physical_fidelity":"not_run","whole_circuit_DSP_qualified":False}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
