"""Exact ideal two-pole stability boundary; independent electrical gang fractions."""
import cmath
import itertools
import json
from fractions import Fraction as F
POSITIONS=tuple(F(n,10)for n in (0,1,5,9,10))
def polynomial(g1,g2,res,grounded_first_cap=False):
    t1=(1000+500000*g1)*F(1,1000000)
    t2=(1000+500000*g2)*F(1,1000000)
    k=2*(33000+100000*res)/133000
    return t1*t2,t1+t2-(0 if grounded_first_cap else t1*k),F(1)
def classify(a,b,c):
    if a<=0 or c<=0:raise ValueError("Invalid positive time-constant model")
    return "stable" if b>0 else "marginal" if b==0 else "unstable"
def roots(a,b,c):
    # Numerically stable quadratic roots for nearly separated real poles.
    d=cmath.sqrt(float(b*b-4*a*c))
    n=-float(b)-d if b>=0 else -float(b)+d
    p=n/(2*float(a));q=float(c)/(float(a)*p)
    return sorted(((p.real,p.imag),(q.real,q.imag)))
def measure():
    rows=[]
    for g1,g2,res in itertools.product(POSITIONS,repeat=3):
        a,b,c=polynomial(g1,g2,res);state=classify(a,b,c)
        rows.append({"gang1_fraction":str(g1),"gang2_fraction":str(g2),"res_fraction":str(res),
            "coefficient_s2":str(a),"coefficient_s":str(b),"coefficient_constant":str(c),
            "conditional_class":state,"roots_per_second":roots(a,b,c),
            "stable_DSP_profile_allowed":state=="stable"})
    wrong=polynomial(F(1),F(0),F(1),True)
    return {"scope":"BMC106_memoryless_ideal_feedback_with_independent_electrical_gang_positions_not_real_tracking",
        "rows":rows,"counts":{key:sum(q["conditional_class"]==key for q in rows)for key in ("stable","marginal","unstable")},
        "grounded_first_cap_mutation_class":classify(*wrong),
        "original_max_mismatch_class":classify(*polynomial(F(1),F(0),F(1))),
        "actual_gang_tracking_and_physical_oscillation_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
