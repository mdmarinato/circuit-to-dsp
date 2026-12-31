"""Original VCF-SV panel CV and tune-resistor loading at ideal summing ports.

Explicit normal-contact choices and fixed resistance fractions; no pot taper,
TL074 finite behavior, CEM3320 control law, calibration or thermal claim.
"""
import argparse,itertools,json,sys,subprocess
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vcf_sv_topology import measure as topology
from scripts import check_len_lfo_analog_threshold as dc_worker

FRACTIONS=(0.,.1,.5,.9,1.)
NORMALS=("patched","bus","ground")
STIMULI=((-3.,2.,-2.,4.),(3.,-2.,2.,-4.)) # explicit pitch, bus, cutoff modulation, resonance modulation
TRIMS=(0.,25000.)
PROBES=("freqpot","freqmod","respot","resp","resn","i(vfreq)","i(vresd)","i(vresa)")
LIMIT=1e-9

def audit(t):
    p={v["ref"]:v for v in t["ledger"]}
    for k,v,nets in (("R5","120K",{"CV-FREQ-POT","Net-(U2C--)"}),("R6","100K",{"CV-FREQ-1VOCT","Net-(U2C--)"}),
        ("R7","100K",{"CV-FREQ-MOD","Net-(U2C--)"}),("R8","68K",{"Net-(R8-Pad1)","Net-(U2C--)"}),
        ("R2","130K",{"CV-RES-POT","Net-(U2D--)"}),("R3","100K",{"CV-RES-MOD-P","Net-(U2D--)"}),
        ("R4","100K",{"CV-RES-MOD-N","Net-(U2A--)"})):
        if p[k]["value"]!=v or set(p[k]["contacts"].values())!=nets:raise ValueError("Exact source CV loading differs: "+k)

def resistor(ref,a,b,r):
    return f"R{ref} {a} {b} {r:.17g}" if r else f"V{ref} {a} {b} 0"

def pitch(normal,stim):
    return dict(zip(NORMALS,(stim[0],stim[1],0.)))[normal]

def deck(q,normal,stim,trim,wrong=False):
    _,_,freq,res=stim
    lo=100000*q;hi=100000*(1-q)
    return ["Forced original VCF-SV panel CV network", "Vrail rail 0 12","Vneg neg 0 -12",
        f"Vpitch pitch 0 {pitch(normal,stim):.17g}",f"Vfmod fmod 0 {freq:.17g}",f"Vrmod rmod 0 {res:.17g}",
        "Vfreq sf 0 0","Vresd sd 0 0","Vresa sa 0 0",
        resistor("RV1a","0","freqpot",lo),resistor("RV1b","freqpot","rail",hi),
        resistor("RV2a","0","freqmod",lo),resistor("RV2b","freqmod","fmod",hi),
        resistor("RV3a","rail","respot",lo),resistor("RV3b","respot","0",hi),
        resistor("RV4a","resp","rmod",lo),resistor("RV4b","rmod","resn",hi),
        "R5 freqpot sf "+("12000" if wrong else "120k"),"R6 pitch sf 100k","R7 freqmod sf 100k",
        "R8 tune sf 68k",resistor("RV6","tune","neg",trim),
        "R2 respot sd 130k","R3 resp sd 100k","R4 resn sa 100k",".op",".end"]

def reference(q,normal,stim,trim):
    _,_,freq,res=stim;l=100000*q;h=100000*(1-q);rth=l*h/100000
    fpot=12*q*120000/(120000+rth);fmod=freq*q*100000/(100000+rth)
    rpot=12*(1-q)*130000/(130000+rth);rp=res*100000/(100000+l);rn=res*100000/(100000+h)
    return (fpot,fmod,rpot,rp,rn,fpot/120000+pitch(normal,stim)/100000+fmod/100000-12/(68000+trim),
            rpot/130000+rp/100000,rn/100000)

def run(lines):
    q=subprocess.run([sys.executable,"-m","scripts.check_len_vcf_sv_cv_passive","--worker"],input=json.dumps(lines),
        text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(q.stdout)

def measure(directory):
    audit(topology(directory));rows=[]
    for q,normal,stim,trim in itertools.product(FRACTIONS,NORMALS,STIMULI,TRIMS):
        actual=run(deck(q,normal,stim,trim));want=reference(q,normal,stim,trim)
        error=float(np.max(abs(np.asarray(actual["values"])-want)))
        rows.append({"fixed_fraction":q,"pitch_normal":normal,"stimuli_v":stim,"tune_trim_ohm":trim,
                     "actual":actual["values"],"reference":want,"max_error_mixed_units":error,"pass":error<=LIMIT})
    neg=float(np.max(abs(np.asarray(run(deck(.5,"patched",STIMULI[0],TRIMS[0],True))["values"])-reference(.5,"patched",STIMULI[0],TRIMS[0]))))
    return {"scope":"original_VCF_SV_passive_CV_panel_and_tune_loading_virtual_summing_ports","probes":PROBES,
            "probe_units":["V"]*5+["A"]*3,"rows":rows,"observations":len(rows)*len(PROBES),
            "absolute_limit_each_SI_unit":LIMIT,"negative_control":{"incorrect_R5_max_error":neg,"refused":neg>LIMIT},
            "actual_contacts_qualified":False,"actual_pot_curve_qualified":False,"CEM3320_control_law_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:
        dc_worker.PROBES=PROBES
        print(json.dumps(dc_worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory:print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require pinned original source.")
