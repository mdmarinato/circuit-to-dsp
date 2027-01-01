"""Twin source CV conditioners under explicit electrical fractions and variants."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts.check_bmc054_level_dc import spice
LIMIT=1e-6
def ref(rail,r,f,g,cv):
    vm=-rail*f;vc=cv*g;zm=100000*f*(1-f);zc=100000*g*(1-g)
    p=vc*r/(r+100000+zc)
    w=vm+(p-vm)*zm/(r+zm)
    u=p+100000*(p-w)/r
    return [w,vc+(p-vc)*zc/(100000+zc),p,u]
def deck(rail,r,f,g,cv):
    return ["BMC116 twin CV conditioner isolated before clamp",f"Vrail vn 0 {-rail}",f"Vcv cv 0 {cv}",
        segment("mtop","vn","main",100000*(1-f)),segment("mbot","main","0",100000*f),
        segment("ctop","cv","mod",100000*(1-g)),segment("cbot","mod","0",100000*g),
        f"Rmain main minus {r}","Rcv mod plus 100k",f"Rref plus 0 {r}","Rfb raw minus 100k",
        "Gamp 0 internal plus minus 1","Ramp internal 0 1e9","Eraw raw 0 internal 0 1",".op",".end"]
def measure():
    rows=[]
    for (rail,r),f,g,cv in itertools.product(((12.,220000.),(15.,270000.)),(0.,.25,.5,1.),(0.,.5,1.),(-8.,-5.,0.,5.,8.)):
        w=ref(rail,r,f,g,cv);a=spice(deck(rail,r,f,g,cv),("main","mod","plus","raw"));err=max(abs(x-y)for x,y in zip(w,a))
        rows.append({"forced_rail_v":rail,"both_source_220k_variant_ohm":r,"main_electrical_fraction":f,"mod_electrical_fraction":g,
                     "forced_cv_v":cv,"expected_v":w,"actual_v":a,"error_v":err,"numeric_pass":err<=LIMIT,
                     "raw_above_5v":w[-1]>5,"raw_below_zero":w[-1]<0,"raw_outside_nominal_amp_rails":abs(w[-1])>=rail})
    return {"scope":"BMC116_identical_freq_and_repeat_CV_conditioner_before_clamp_with_source_variants",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
        "above_5v_count":sum(q["raw_above_5v"]for q in rows),"below_zero_count":sum(q["raw_below_zero"]for q in rows),
        "amp_rail_refusals":sum(q["raw_outside_nominal_amp_rails"]for q in rows),
        "actual_TL074_clamps_ADC_sampling_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
