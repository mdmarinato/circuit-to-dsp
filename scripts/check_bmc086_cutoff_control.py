"""One visible CVIN and loaded cutoff control, with separate 15V resistor variants."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts import check_len_lfo_analog_threshold as worker

PRIOR="4f11506ba58650e5cc2d24495f6e225f37e411168e491d0b3d285033238e8fea"
CONFIGS=((12.,100000.),(15.,100000.),(15.,120000.),(15.,150000.))
FRACTIONS=((0.,0.),(1.,1.),(.25,.75),(.75,.25),(.5,.5),(1.,0.))
CV=(-5.,0.,5.)
PROBES=("freq","cvw","minus","lower","upper")
A=1e8
LIMIT=1e-8


def reference(rail,r,f,cv):
    ff,fcv=f
    rf=100000*ff*(1-ff);rcv=100000*fcv*(1-fcv)
    vi=rail*ff;vc=cv*fcv
    inv=(vi/(rf+r)+vc/(rcv+100000))/(1/(rf+r)+1/(rcv+100000)+(1+A)/22000)
    freq=(vi*r+inv*rf)/(r+rf)
    cvw=(vc*100000+inv*rcv)/(100000+rcv)
    lower=-A*inv;upper=-A*lower/(A+2)
    return np.array([freq,cvw,inv,lower,upper])


def deck(rail,r,f,cv,*,mutant=False):
    ff,fcv=f
    return ["Original BMC086 single-CVIN cutoff sum",f"Vrail rail 0 {rail}",f"Vcv cv 0 {cv}",
            segment("freqtop","rail","freq",100000*(1-ff)),segment("freqbot","freq","0",100000*ff),
            segment("cvtop","cv","cvw",100000*(1-fcv)),segment("cvbot","cvw","0",100000*fcv),
            f"Rfreq freq minus {r}","Rcv cvw minus 100k","Rfb lower minus 22k",
            "Eamp lower 0 0 minus 100meg","Rinv lower inv2 100k",
            "Rinvfb upper inv2 "+("22k"if mutant else"100k"),"Esecond upper 0 0 inv2 100meg",".op",".end"]


def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc086_cutoff_control","--worker"],
                     input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)["values"]


def measure():
    if sha256((ROOT/"database/source-revision-audits/bmc086-intake-772.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Exact source differs")
    rows=[]
    for (rail,r),f,cv in itertools.product(CONFIGS,FRACTIONS,CV):
        expected=reference(rail,r,f,cv);actual=run(deck(rail,r,f,cv));e=float(max(abs(actual-expected)))
        rows.append({"rail_v":rail,"freq_wiper_resistor_ohm":r,"electrical_fractions":f,"visible_cv_v":cv,
                     "actual":actual,"expected":expected.tolist(),"max_error_v":e,"pass":e<=LIMIT})
    mutant=run(deck(12.,100000.,(1.,1.),5.,mutant=True))
    e=float(max(abs(mutant-reference(12.,100000.,(1.,1.),5.))))
    if e<=LIMIT:raise ValueError("Wrong inverter feedback escaped")
    return {"scope":"BMC086_single_visible_CVIN_loaded_cutoff_sum_and_opposite_control_boundaries_finite_ideal",
            "source_sha256":PRIOR,"limit_v":LIMIT,"rows":rows,"passes":sum(r["pass"]for r in rows),
            "wrong_inverter_feedback_error_v":e,"nominal_12v_max_freq_only_lower_v":float(reference(12.,100000.,(1.,0.),0.)[3]),
            "15v_resistor_variants_max_freq_only_lower_v":{str(int(r)):float(reference(15.,r,(1.,0.),0.)[3])for r in (100000.,120000.,150000.)},
            "BOM_15v_untested":True,"second_CV_input_not_invented":True,"actual_diode_control_loading_and_pot_taper_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--worker",action="store_true")
    if p.parse_args().worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    else:print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
