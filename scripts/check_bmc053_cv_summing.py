"""BMC053 conditional CV summing port currents, not OTA current transfer."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts.check_bmc054_level_dc import spice,A,LIMIT
FRACTIONS=((0.,0.,.5,.5),(.3,.7,.4,.6),(1.,1.,.25,.75))
MODS=(-5.,0.,5.)
OFFSET_CASES=(("forced_normal_5v",5.),("forced_external",-.8),("forced_external",2.))
RAILS=(12.,15.)
PROBES=("modw","modinv","offw","trimp","trimn","i(vsump)","i(vsumn)")
def loaded(v,f,load,lo=0.):
    upper=(1-f)*100000;lower=f*100000
    if upper==0:return v
    if lower==0:return lo
    return (v/upper+lo/lower)/(1/upper+1/lower+1/load)
def reference(fracs,mod,offset,rail):
    fm,fo,fp,fn=fracs
    input_z=100000+100000/(A+1);mod_z=1/(1/100000+1/input_z)
    mw=loaded(mod,fm,mod_z);mi=-A/(A+2)*mw
    ow=loaded(offset,fo,50000)
    tp=loaded(rail,fp,330000,-rail);tn=loaded(rail,fn,330000,-rail)
    return [mw,mi,ow,tp,tn,mw/100000+ow/100000+tp/330000,mi/100000+ow/100000+tn/330000]
def deck(fracs,mod,offset,rail):
    fm,fo,fp,fn=fracs;lines=["BMC053 imposed CV summing nodes",f"Vmod modsrc 0 {mod}",f"Voff offsrc 0 {offset}",
            f"Vp vp 0 {rail}",f"Vn vn 0 {-rail}","Vsump sump 0 0","Vsumn sumn 0 0"]
    for name,source,w,ground,f in (("mod","modsrc","modw","0",fm),("off","offsrc","offw","0",fo),
        ("trimp","vp","trimp","vn",fp),("trimn","vp","trimn","vn",fn)):
        lines += [segment("top"+name,source,w,100000*(1-f)),segment("bot"+name,w,ground,100000*f)]
    lines += ["RmP modw sump 100k","Ri modw minus 100k","Rf modinv minus 100k","Gamp 0 internal 0 minus 1","Ramp internal 0 1e9",
              "Ebuf modinv 0 internal 0 1","RmN modinv sumn 100k","RoP offw sump 100k","RoN offw sumn 100k",
              "RtP trimp sump 330k","RtN trimn sumn 330k",".op",".end"]
    return lines
def measure():
    rows=[]
    for f,m,(kind,off),rail in itertools.product(FRACTIONS,MODS,OFFSET_CASES,RAILS):
        want=reference(f,m,off,rail);got=spice(deck(f,m,off,rail),PROBES);err=max(abs(a-b)for a,b in zip(got,want))
        rows.append({"electrical_fractions":f,"forced_mod_v":m,"offset_state":kind,"forced_offset_v":off,"forced_rail_v":rail,
                     "expected_v_and_a":want,"actual_v_and_a":got,"max_error_v_or_a":err,"pass":err<=LIMIT})
    return {"scope":"BMC053_common_CV_port_currents_with_imposed_virtual_summing_nodes",
            "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v_or_a":LIMIT,
            "normal_offset_5V_is_forced_not_regulator_proof":True,
            "actual_PNP_diode_OTA_current_transfer_or_calibration_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
