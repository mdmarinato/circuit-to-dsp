"""Actual isolated VCF4P cutoff/Q CV stages under forced chip boundaries."""
import argparse,itertools,json,sys,subprocess
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vcf4p_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA,TL072_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts import check_len_lfo_analog_threshold as dc_worker

# cutoff knob, cutoff modulation knob, resonance knob/mod, RV9/RV10,
# external pitch CV, external cutoff mod, external Q mod
CASES=((.15,.2,.25,.3,.5,.5,0.,1.,2.),
       (.5,.5,.65,.65,.3,.7,2.,-1.,1.),
       (.85,.8,.9,.8,.2,.2,4.,5.,5.),
       (.1,.4,.1,.6,.8,.9,-3.,-2.,-5.))
SOURCES=(0.,1000.)
TEMPCO=(830.,890.,1000.)
PROBES=("freqbuf","resbuf","expo","qdriver","vq#branch")
VLIMIT=.02
ILIMIT=1e-6
EXPO_RANGE=(-.1,.3)
Q_RANGE=(0.,.0005)


def line(k,a,b,r):
    return f"R{k} {a} {b} {r:.17g}" if r else f"V{k} {a} {b} 0"


def pot(k,top,q):
    return [line(k+"a","0",k,q*100000),line(k+"b",k,top,(1-q)*100000)]


def deck(m74,m72,case,rs,tempco,wrong=False):
    f,fm,q,qm,trim9,trim10,pitch,extfm,extq=case
    rows=["Forced VCF4P CV control network","Vplus vp 0 12","Vminus vn 0 -12",
          f"Vpitch srcp 0 {pitch}",line("srcp","srcp","pitch",rs),
          f"Vmod srcm 0 {extfm}",line("srcm","srcm","modtip",rs),
          f"Vres srcr 0 {extq}",line("srcr","srcr","qtip",rs)]
    for k,top,v in (("fpot","vp",f),("fmod","modtip",fm),("qpot","vp",q),("qmod","qtip",qm)):
        rows.extend(pot(k,top,v))
    rows.extend(("R26 fpot fminus 100k","R27 pitch fminus 100k","R28 fmod fminus 100k",
                 "R29 fminus trim9 160k",line("rv9","trim9","vn",trim9*10000),
                 "R30 fminus freqbuf 100k","Xfreq 0 fminus vp vn freqbuf TL074",
                 f"R31 freqbuf trim10 {27000 if wrong else 33000}",line("rv10","trim10","expo",trim10*10000),
                 f"Rtemp expo 0 {tempco}",
                 "R17 qpot qminus 240k","R18 qmod qminus 200k","R19 qminus resbuf 100k",
                 "Xres 0 qminus vp vn resbuf TL074","R20 resbuf minusb 100k","R21 minusb qdriver 100k",
                 "Xq 0 minusb vp vn qdriver TL072","R22 qdriver qpin 20k","Vq qpin 0 0"))
    return rows+m74.strip().splitlines()+m72.strip().splitlines()+[".op",".end"]


def wiper(top,q,load,rs=0.):
    if q==0:return 0.
    # q fixed lower resistance / full 100k, drive impedance into upper leg.
    bottom=1/(1/(q*100000)+1/load)
    return top*bottom/(rs+(1-q)*100000+bottom)


def reference(case,rs,tempco):
    f,fm,q,qm,t9,t10,pitch,extfm,extq=case
    fpot=wiper(12,f,100000);fmod=wiper(extfm,fm,100000,rs)
    pitch*=100000/(100000+rs)
    freq=-100000*(fpot/100000+pitch/100000+fmod/100000-12/(160000+t9*10000))
    expo=freq*tempco/(33000+t10*10000+tempco)
    qpot=wiper(12,q,240000);qmod=wiper(extq,qm,200000,rs)
    res=-100000*(qpot/240000+qmod/200000)
    return [freq,res,expo,-res,-res/20000]


def run(lines):
    q=subprocess.run([sys.executable,"-m","scripts.check_len_vcf4p_control","--worker"],input=json.dumps(lines),
                    text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(q.stdout)["values"]


def measure(directory,tl074,tl072):
    topology(directory);m74=translate_linear_poly(model_bytes(tl074,TL074_SHA));m72=translate_linear_poly(model_bytes(tl072,TL072_SHA));rows=[]
    for case,rs,temp in itertools.product(CASES,SOURCES,TEMPCO):
        actual=run(deck(m74,m72,case,rs,temp));want=reference(case,rs,temp);err=abs(np.asarray(actual)-want)
        finite_pass=bool(max(err[:-1])<=VLIMIT and err[-1]<=ILIMIT)
        nominal=bool(EXPO_RANGE[0]<=actual[2]<=EXPO_RANGE[1] and Q_RANGE[0]<=actual[4]<=Q_RANGE[1])
        rows.append({"control_case":case,"source_ohm":rs,"conditional_tempco_ohm":temp,"actual":actual,"ideal":want,
            "max_voltage_error_V":float(max(err[:-1])),"Q_current_error_A":float(err[-1]),
            "linear_reference_pass":finite_pass,"manufacturer_nominal_port_range_eligible":nominal,
            "combined_boundary_pass":finite_pass and nominal})
    args=(CASES[0],1000.,890.)
    mutant=run(deck(m74,m72,*args,wrong=True))
    err=abs(mutant[2]-reference(*args)[2])
    if err<=VLIMIT:raise ValueError("Wrong cutoff scale resistor escaped check.")
    return {"scope":"actual_translated_TL074_TL072_VCF4P_control_only_forced_Q_and_resistive_TEMPCO",
            "TL074_model_sha256":TL074_SHA,"TL072_model_sha256":TL072_SHA,"probes":PROBES,"rail_v":12,
            "voltage_limit_v":VLIMIT,"Q_current_limit_A":ILIMIT,"manufacturer_expo_range_V":EXPO_RANGE,"manufacturer_Q_range_A":Q_RANGE,
            "rows":rows,"observations":sum(len(r["actual"]) for r in rows),
            "linear_cases_passed":sum(r["linear_reference_pass"] for r in rows),
            "nominal_port_cases_eligible":sum(r["manufacturer_nominal_port_range_eligible"] for r in rows),
            "combined_boundary_cases_passed":sum(r["combined_boundary_pass"] for r in rows),
            "wrong_scale_resistor_expo_voltage_difference_V":err,
            "actual_TEMPCO_thermal_behavior_included":False,"actual_Q_port_behavior_included":False,
            "actual_cutoff_or_resonance_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("directory","tl074","tl072"):p.add_argument("--"+k,type=Path)
    p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:
        dc_worker.PROBES=PROBES
        print(json.dumps(dc_worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074 and a.tl072:print(json.dumps(measure(a.directory,a.tl074,a.tl072),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require pinned source and exact manufacturer macros.")
