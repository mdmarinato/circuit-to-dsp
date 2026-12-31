"""Source slider loading and forced CV/reference current; conditional required VCA gain."""
import argparse,itertools,json,math,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_parts import measure as parts
from scripts.check_super_vcas_intake import pinned
from scripts.check_super_vcas_visual_boundary import BOM,bom_rows
from scripts import check_len_lfo_analog_threshold as worker

POTS=(8000.,10000.,12000.)
FRACTIONS=(0.,.25,.5,.75,1.)
CVS=(0.,2.5,5.)
PROBES=("wiper","i(vsum)","i(vrefsense)")
LIMIT=1e-10

def segment(name,a,b,r):
    return f"R{name} {a} {b} {r:.17g}" if r else f"Vshort{name} {a} {b} 0"

def deck(pot,f,cv,*,wrong=False):
    return ["VCAs original slider-CV passive boundary",
            "Vpos pos 0 5","Vneg neg 0 -5",f"Vcv cv 0 {cv}",
            segment("top","pos","wiper",pot*(1-f)),segment("bottom","wiper","0",pot*f),
            "R15 cv sum 100k","R16 wiper sum "+("10k" if wrong else "100k"),
            "R20 neg sum 10meg","Vsum sum 0 0","R17 neg refsum 100k",
            "Vrefsense refsum 0 0",".op",".end"]

def reference(pot,f,cv):
    rb=pot*f;rt=pot*(1-f)
    loaded=0. if rb==0 else 1/(1/rb+1/100000)
    w=5*loaded/(rt+loaded)
    return [w,cv/100000+w/100000-5/10000000,-5/100000]

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_super_vcas_slider_cv","--worker"],
        input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory,part_doc_dir):
    source=parts(directory,part_doc_dir)
    if source["slider"]["nominal_ohm"]!=10000 or source["slider"]["standard_tolerance_fraction"]!=.2:
        raise ValueError("Original slider document differs")
    bom=bom_rows(pinned(directory)[BOM])
    for suffix in (1,2):
        for ref,value in {"R15":"100kΩ 1% 0603","R16":"100kΩ 1% 0603","R17":"100kΩ 1% 0603","R20":"10MΩ 1% 0603",
                          "R31":"100kΩ 1% 0603","R32":"100kΩ 1% 0603","R33":"100kΩ 1% 0603","R36":"10MΩ 1% 0603"}.items():
            if bom.get(f"{ref}_{suffix}")!=value:raise ValueError("Original CV resistors differ")
    candidate=json.loads((ROOT/"database/source-revision-audits/super-svfs-v2164-616.json").read_bytes())
    if candidate["manufacturer_nominal_control_scale_V_per_dB"]!=-.033 or candidate["manufacturer_gain_range_dB"]!=[-100,20]:
        raise ValueError("Previously pinned V2164 family bounds differ")
    rows=[]
    for pot,f,cv in itertools.product(POTS,FRACTIONS,CVS):
        want=reference(pot,f,cv);actual=run(deck(pot,f,cv))["values"]
        error=float(max(abs(np.asarray(actual)-want)))
        # Required ideal multiplier to balance the negative reference cell
        # into the same virtual-ground node. Not a solved V2164 closed loop.
        required=want[1]/(-want[2])
        control=-.033*(20*math.log10(required)) if required>0 else None
        rows.append({"slider_end_to_end_ohm":pot,"electrical_fraction_from_ground":f,"forced_CV_V":cv,
                     "actual":actual,"independent":want,"max_error":error,"numeric_pass":error<=LIMIT,
                     "required_positive_current_multiplier":required,
                     "required_nominal_control_V":control,
                     "within_candidate_gain_range":1e-5<=required<=10,
                     "within_candidate_nonnegative_control_range":1e-5<=required<=1})
    wrong=run(deck(10000,.5,2.5,wrong=True))["values"]
    neg=float(max(abs(np.asarray(wrong)-reference(10000,.5,2.5))))
    if neg<=LIMIT:raise ValueError("Incorrect slider summing resistor escaped")
    return {"scope":"VCAs_forced_slider_and_CV_current_balance_not_solved_V2164_control_loop",
            "probes":PROBES,"limit":LIMIT,"cases":len(rows),"numeric_passes":sum(r["numeric_pass"]for r in rows),
            "required_gain_in_candidate_range":sum(r["within_candidate_gain_range"]for r in rows),
            "required_gain_in_candidate_nonnegative_control_range":sum(r["within_candidate_nonnegative_control_range"]for r in rows),
            "rows":rows,"wrong_R16_error":neg,"candidate_nominal_control_slope_V_per_dB":-.033,
            "actual_diode_clamp_and_V2164_current_law_qualified":False,
            "actual_slider_end_resistance_and_orientation_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--part-docs",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.part_docs:print(json.dumps(measure(a.directory,a.part_docs),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require exact source and part documents")
