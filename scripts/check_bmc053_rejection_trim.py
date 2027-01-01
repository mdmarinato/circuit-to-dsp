"""Separate revision differential inputs under imposed high-impedance OTA boundary."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts.check_bmc054_level_dc import spice,LIMIT
from scripts.check_bmc053_audio_input_revisions import REVISIONS,reference as audio_ref
from scripts.check_bmc053_cv_summing import loaded
TRIMS=((0.,1.),(.25,.75),(.5,.5),(.75,.25),(1.,0.))
FRACTIONS=(0.,.5,1.)
DRIVES=(-5.,0.,5.)
RAILS=(12.,15.)
PROBES=("aw","ap","an","rp","rn","mp","mn")
def reference(rev,f,v,trims,rail):
    feed,shunt=REVISIONS[rev]
    aw,ap,an=audio_ref(rev,f,v)
    rp,rn=[loaded(rail,t,100000+shunt,-rail)for t in trims]
    mp,mn=[w*shunt/(100000+shunt)for w in (rp,rn)]
    return [aw,ap,an,rp,rn,mp,mn]
def deck(rev,f,v,trims,rail):
    feed,shunt=REVISIONS[rev]
    lines=["BMC053 imposed high impedance OTA input pins",f"Vbuf buf 0 {v}",f"Vp vp 0 {rail}",f"Vn vn 0 {-rail}",
           segment("atop","buf","aw",100000*(1-f)),segment("abot","aw","0",100000*f)]
    for tag,t in zip(("p","n"),trims):
        lines += [f"Raf{tag} aw a{tag} {feed}",f"Ras{tag} a{tag} 0 {shunt}",
                  segment("rtop"+tag,"vp","r"+tag,100000*(1-t)),segment("rbot"+tag,"r"+tag,"vn",100000*t),
                  f"Rrf{tag} r{tag} m{tag} 100k",f"Rrs{tag} m{tag} 0 {shunt}"]
    return lines+[".op",".end"]
def measure():
    rows=[]
    for rev,f,v,trims,rail in itertools.product(REVISIONS,FRACTIONS,DRIVES,TRIMS,RAILS):
        expected=reference(rev,f,v,trims,rail);actual=spice(deck(rev,f,v,trims,rail),PROBES)
        ed=[expected[1]-expected[5],expected[2]-expected[6]]
        ad=[actual[1]-actual[5],actual[2]-actual[6]]
        err=max(abs(a-b)for a,b in zip(expected+ed,actual+ad))
        rows.append({"revision":rev,"audio_fraction":f,"forced_buffer_v":v,"rejection_fractions":trims,"forced_rail_v":rail,
                     "expected_nodes_v":expected,"actual_nodes_v":actual,"expected_differential_v":ed,"actual_differential_v":ad,
                     "max_error_v":err,"pass":err<=LIMIT})
    return {"scope":"BMC053_separate_revision_differential_input_bias_networks_under_high_impedance_OTA_boundary",
            "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v":LIMIT,
            "actual_OTA_input_impedance_diode_and_rejection_calibration_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
