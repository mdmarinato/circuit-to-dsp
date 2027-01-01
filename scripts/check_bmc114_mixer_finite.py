"""Finite-gain shared-bus solution; keeps ideal-reference and physical refusals."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc114_mixer_dc import POSITIONS,DRIVES,deck,LIMIT
from scripts.check_bmc054_level_dc import spice
A=1e9
def coefficients(f):
    """Currents into minus/plus; I = a*(x-m) + b*(p-m)."""
    rs=10000.;rp=100000.
    if f==0:return (1/rs,1/rp,0.,-1/rp)
    if f==1:return (0.,1/rp,1/rs,-1/rs-1/rp)
    gs=1/rs;gm=1/(rp*f);gp=1/(rp*(1-f));s=gs+gm+gp
    return (gm*gs/s,gm*gp/s,gp*gs/s,gp*(gp/s-1))
def finite(f,x):
    c=[coefficients(t)for t in f]
    am=sum(t[0]for t in c);bm=sum(t[1]for t in c)
    ap=sum(t[2]for t in c);bp=sum(t[3]for t in c)
    xm=sum(t[0]*v for t,v in zip(c,x));xp=sum(t[2]*v for t,v in zip(c,x))
    # m-y = Rf*Iminus, p = Rg*Iplus, p=m+y/A.
    a=1/100000+am;b=-1/100000-bm/A
    d=1/100000+ap;e=(1/100000-bp)/A
    det=a*e-b*d
    m=(xm*e-b*xp)/det;y=(a*xp-xm*d)/det;p=m+y/A
    w=[]
    for t,v in zip(f,x):
        if t==0:w.append(m)
        elif t==1:w.append(p)
        else:
            gs=1/10000;gm=1/(100000*t);gp=1/(100000*(1-t))
            w.append((gs*v+gm*m+gp*p)/(gs+gm+gp))
    return [m,p,y,*w]
def measure():
    prior=json.loads((ROOT/"database/source-revision-audits/bmc114-mixer-dc-1048.json").read_text())
    rows=[]
    for q in prior["rows"]:
        f=q["electrical_fractions_from_pin1"];x=q["imposed_band_v"]
        w=finite(f,x);d,p=deck(f,x);a=spice(d,p)
        err=max(abs(i-j)for i,j in zip(w,a))
        rows.append({"electrical_fractions_from_pin1":f,"imposed_band_v":x,"actual_v":a,"expected_v":w,"error_v":err,
             "numeric_pass":err<=LIMIT,"prior_ideal_pass":q["numeric_pass"],
             "within_nominal_12v_rails":q["within_nominal_12v_rails"]})
    return {"scope":"BMC114_finite_1e9_gain_shared_mixer_alternative_reference",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),
        "limit_v":LIMIT,"prior_ideal_refusals":sum(not q["prior_ideal_pass"]for q in rows),
        "nominal_rail_refusals":sum(not q["within_nominal_12v_rails"]for q in rows),
        "actual_TL074_and_whole_circuit_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
