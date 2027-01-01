"""All four simultaneous spread outputs, loaded controls and explicit rail feasibility guard."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts import check_len_lfo_analog_threshold as worker

PRIOR="69d0acc0769208e4796e9b518cc7f34d6f71b55829226167b7891228fedc66c8"
RAILS=(12.,15.)
FRACTIONS=((0.,0.),(.1,.5),(.25,.25),(.5,.75),(1.,1.))
DRIVES=((-5.,-5.),(0.,0.),(3.,-3.),(5.,5.))
LOAD_CASES=((0.,(100000.,100000.,100000.,100000.)),(1000.,(10000.,100000.,10000.,100000.)))
A=1e8
LIMIT=1e-7
PROBES=("spreadw","cvw","suminv","s1","s2","mainbuf","plus1","plus2","minus1","minus2","outp1","outp2","outm1","outm2")


def reference(rail,f,drive,rs,loads):
    main,cv=drive;fs,fc=f
    ts=100000*fs*(1-fs);tc=100000*fc*(1-fc)
    vs=rail*fs;vc=cv*fc
    z1=100000+ts;z2=100000+tc
    inv=(vs/z1+vc/z2)/(1/z1+1/z2+(1+A)/100000)
    w1=(vs*100000+inv*ts)/z1;w2=(vc*100000+inv*tc)/z2
    first=-A*inv;s1=-A/(A+2)*first;s2=2*A/(A+2)*s1
    mb=A/(A+1)*main*100000/(100000+rs)
    pp=[A*A*(mb+s)/((A+2)*(A+3))for s in (s1,s2)]
    mm=[A*(mb-s)/(A+2)for s in (s1,s2)]
    raw=pp+mm
    vals=[w1,w2,first,s1,s2,mb]+raw+[v*l/(1000+l)for v,l in zip(raw,loads)]
    # Necessary, not sufficient: also catch the intermediate positive branches.
    stages=[first,s1,s2,mb,*raw,*[-A*(mb+s)/(A+3)for s in (s1,s2)]]
    return vals,stages


def deck(rail,f,drive,rs,loads,*,mutant=False):
    main,cv=drive;fs,fc=f
    lines=["Original CV spreader finite-ideal four-output boundary",f"Vrail rail 0 {rail}",
           f"Vcv cv 0 {cv}",f"Vmain main 0 {main}",segment("main_source","main","jack",rs),
           "Rmain jack 0 100k",f"Ebuf mainbuf 0 jack mainbuf {A}",
           segment("spreadtop","rail","spreadw",100000*(1-fs)),segment("spreadbot","spreadw","0",100000*fs),
           segment("cvtop","cv","cvw",100000*(1-fc)),segment("cvbot","cvw","0",100000*fc),
           "Rspread spreadw sum 100k","Rcv cvw sum 100k","Rfbfirst suminv sum 100k",f"Efirst suminv 0 0 sum {A}",
           "Rsi suminv inv1 100k","Rsf s1 inv1 100k",f"Espread s1 0 0 inv1 {A}",
           "Rgaininv s1gain 0 100k","Rgainfb s2 s1gain 100k",f"Edouble s2 0 s1 s1gain {A}"]
    for i,s in enumerate(("s1","s2"),1):
        lines.extend([f"Rplusmain{i} mainbuf pneg{i} 100k",f"Rplusspread{i} {s} pneg{i} 100k",
                      f"Rplusfb{i} pinter{i} pneg{i} 100k",f"Eplusinter{i} pinter{i} 0 0 pneg{i} {A}",
                      f"Rplusinv{i} pinter{i} pneg2{i} 100k",f"Rplusoutfb{i} plus{i} pneg2{i} 100k",
                      f"Eplusout{i} plus{i} 0 0 pneg2{i} {A}",
                      f"Rminusmain{i} mainbuf mpos{i} 100k",f"Rminusground{i} mpos{i} 0 100k",
                      f"Rminusspread{i} {s} mneg{i} 100k",f"Rminusfb{i} minus{i} mneg{i} "+("47k"if mutant and i==2 else"100k"),
                      f"Eminusout{i} minus{i} 0 mpos{i} mneg{i} {A}"])
    for raw,node,l in zip(("plus1","plus2","minus1","minus2"),("outp1","outp2","outm1","outm2"),loads):
        lines.extend([f"Rseries{node} {raw} {node} 1k",f"Rload{node} {node} 0 {l}"])
    return lines+[".op",".end"]


def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc041_four_outputs","--worker"],
                     input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)["values"]


def measure():
    if sha256((ROOT/"database/source-revision-audits/bmc041-intake-785.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Original source differs")
    rows=[]
    for rail,f,drive,(rs,loads) in itertools.product(RAILS,FRACTIONS,DRIVES,LOAD_CASES):
        want,stages=reference(rail,f,drive,rs,loads)
        peak=max(abs(x)for x in stages)
        row={"rail_v":rail,"electrical_fractions":f,"forced_main_and_cv_v":drive,
             "main_source_ohm":rs,"receiver_loads_ohm":loads,"required_ideal_peak_internal_v":peak}
        if peak>=rail:
            row["status"]="refused_ideal_above_or_at_supply"
        else:
            actual=run(deck(rail,f,drive,rs,loads));er=max(abs(a-b)for a,b in zip(actual,want))
            row.update(status="conditional_finite_ideal",actual=actual,expected=want,max_error_v=er,pass_all=er<=LIMIT)
        rows.append(row)
    a=run(deck(12.,(.1,.5),(3.,-3.),1000.,LOAD_CASES[1][1],mutant=True))
    want,_=reference(12.,(.1,.5),(3.,-3.),1000.,LOAD_CASES[1][1])
    err=abs(a[-1]-want[-1])
    if err<=LIMIT:raise ValueError("Incorrect minus-two feedback escaped")
    tested=[r for r in rows if "pass_all"in r]
    return {"scope":"BMC041_all_four_loaded_outputs_finite_ideal_and_necessary_rail_guard",
            "source_sha256":PRIOR,"limit_v":LIMIT,"probes":PROBES,"rows":rows,"tested":len(tested),
            "passes":sum(r["pass_all"]for r in tested),"rail_refusals":len(rows)-len(tested),
            "wrong_minus2_feedback_error_v":err,"actual_TL074_TL072_headroom_and_taper_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--worker",action="store_true")
    if p.parse_args().worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    else:print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
