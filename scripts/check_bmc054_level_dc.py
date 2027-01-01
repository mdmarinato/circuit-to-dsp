"""BMC054 input level pot loaded by finite ideal unity inverter."""
import itertools
import json
import sys
import subprocess
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
FRACTIONS=(0.,.1,.5,.9,1.)
SOURCES=(0.,1000.,10000.)
DRIVES=(-5.,.25,5.)
A=1e9
LIMIT=1e-7
PROBES=("pad","wiper","out")
def reference(fraction,rs,v):
    lower=100000*fraction;upper=100000-lower
    stage=100000+100000/(A+1)
    effective=lower*stage/(lower+stage)
    denominator=rs+upper+effective
    w=0. if effective==0 else v*effective/denominator
    pad=v if rs==0 else v*(upper+effective)/denominator
    return [pad,w,-A*100000/(100000+(A+1)*100000)*w]
def deck(fraction,rs,v):
    return ["BMC054 visible level stage finite ideal",f"Vsource src 0 {v}",segment("source","src","pad",rs),
            segment("top","pad","wiper",(1-fraction)*100000),segment("bottom","wiper","0",fraction*100000),
            "Rin wiper minus 100k","Rfb out minus 100k","Gamp 0 internal 0 minus 1","Ramp internal 0 1e9",
            "Ebuffer out 0 internal 0 1",".op",".end"]
def spice(lines,probes=PROBES):
    code="import json,sys;from scripts import check_len_lfo_analog_threshold as w;w.PROBES="+repr(probes)+";print(json.dumps(w.worker(json.load(sys.stdin)),allow_nan=False))"
    p=subprocess.run([sys.executable,"-c",code],input=json.dumps(lines),text=True,cwd=ROOT,capture_output=True,check=True,timeout=30)
    return json.loads(p.stdout)["values"]
def measure():
    raw=(ROOT/"database/source-revision-audits/bmc054-visible-connectivity-910.json").read_bytes()
    digest=sha256(raw).hexdigest()
    if digest!="9d9b539d105b405cd6ae79b5559159e12790dc19aaf81629f8e6969394e71e88":raise ValueError("Visible source receipt changed")
    rows=[]
    for f,rs,v in itertools.product(FRACTIONS,SOURCES,DRIVES):
        want=reference(f,rs,v);got=spice(deck(f,rs,v));err=max(abs(a-b)for a,b in zip(got,want))
        rows.append({"electrical_level_fraction":f,"imposed_source_ohm":rs,"input_v":v,"expected":want,"actual":got,"max_error_v":err,"pass":err<=LIMIT})
    mid=next(q for q in rows if q["electrical_level_fraction"]==.5 and q["imposed_source_ohm"]==0 and q["input_v"]==5.)
    return {"scope":"BMC054_visible_single_level_track_loaded_by_finite_ideal_inverter",
            "visible_source_receipt_sha256":digest,"rows":rows,"passes":sum(r["pass"]for r in rows),"limit_v":LIMIT,
            "midpoint_unloaded_assumption_error_v":abs(mid["actual"][1]-2.5),
            "actual_pot_taper_source_TL074_headroom_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
