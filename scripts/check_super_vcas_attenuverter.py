"""Visible source attenuverter conditional DC with forced virtual-ground VCA input."""
import argparse,itertools,json,sys,subprocess
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_intake import pinned
from scripts.check_super_vcas_visual_boundary import BOM,bom_rows
from scripts.check_super_vcas_parts import measure as parts
from scripts import check_len_lfo_analog_threshold as worker

FRACTIONS=(0.,.25,.5,.75,1.)
SIGNALS=(-5.,-2.5,0.,2.5,5.)
SOURCE_RESISTANCES=(0.,1000.,10000.)
A=1e8
LIMIT=2e-6
PROBES=("jack","wiper","amp","i(vsense)")

def segment(name,a,b,r):
    return f"R{name} {a} {b} {r:.17g}" if r else f"Vshort{name} {a} {b} 0"

def deck(f,v,r,*,wrong=False):
    return ["VCAs visible attenuverter isolated DC",
            f"Vdrive src 0 {v:.17g}",segment("source","src","jack",r),
            segment("potTop","jack","wiper",10000*(1-f)),segment("potBottom","wiper","0",10000*f),
            "R27 jack wiper "+("10k" if wrong else "100k"),"R30 wiper 0 100k",
            "R22 jack minus 100k","R23 amp minus 100k",f"Eamp amp 0 wiper minus {A:.17g}",
            "R24 amp vca 30k","R28 vca stab 510","C14 stab 0 560p","Vsense vca 0 0",".op",".end"]

def parallel(r):
    return 0. if r==0 else 1/(1/r+1/100000)

def reference(f,v,r):
    top=parallel(10000*(1-f));bottom=parallel(10000*f)
    ratio=bottom/(top+bottom)
    gin=(1-ratio)/100000+1/(top+bottom)
    jack=v/(1+r*gin)
    wiper=ratio*jack
    amp=2*wiper-jack
    return [jack,wiper,amp,amp/30000]

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_super_vcas_attenuverter","--worker"],
        input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory,part_doc_dir):
    source=parts(directory,part_doc_dir)
    if source["rotary"]["nominal_BOM_ohm"]!=10000 or source["rotary"]["archived_electrical_taper_and_tolerance"]is not None:
        raise ValueError("Original rotary boundary differs")
    bom=bom_rows(pinned(directory)[BOM])
    for suffix in (1,2):
        for ref,value in {"R22":"100kΩ 1% 0603","R23":"100kΩ 1% 0603","R24":"30kΩ 1% 0603","R27":"100kΩ 1% 0603",
                          "R30":"100kΩ 1% 0603","R28":"510Ω 1% 0603","C14":"560p 0603",
                          "R38":"100kΩ 1% 0603","R39":"100kΩ 1% 0603","R40":"30kΩ 1% 0603","R43":"100kΩ 1% 0603",
                          "R46":"100kΩ 1% 0603","R44":"510Ω 1% 0603","C20":"560p 0603"}.items():
            if bom.get(f"{ref}_{suffix}")!=value:raise ValueError("Original audio attenuverter passives differ")
    rows=[]
    for f,v,r in itertools.product(FRACTIONS,SIGNALS,SOURCE_RESISTANCES):
        want=reference(f,v,r);actual=run(deck(f,v,r))["values"]
        error=float(max(abs(np.asarray(actual)-want)))
        rows.append({"electrical_fraction_from_ground":f,"forced_source_V":v,"hypothetical_source_resistance_ohm":r,
                     "actual":actual,"independent_ideal":want,"max_error":error,"pass":error<=LIMIT})
    wrong=run(deck(.5,5,1000,wrong=True))["values"]
    neg=float(max(abs(np.asarray(wrong)-reference(.5,5,1000))))
    if neg<=LIMIT:raise ValueError("Wrong R27 escaped")
    return {"scope":"VCAs_visible_audio_attenuverter_forced_DC_nominal_electrical_positions",
            "probes":PROBES,"limit":LIMIT,"cases":len(rows),"passes":sum(v["pass"]for v in rows),
            "rows":rows,"wrong_R27_error":neg,"rotary_actual_taper_and_tolerance":None,
            "conditional_linear_amplifier_gain":A,"actual_TL074_and_V2164_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--part-docs",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.part_docs:print(json.dumps(measure(a.directory,a.part_docs),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require exact source and part documents")
