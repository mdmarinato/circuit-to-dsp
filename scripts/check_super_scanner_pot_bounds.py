"""Conditional original pot total/residual sensitivity from archived limits."""
import argparse,itertools,json,sys
from hashlib import sha1,sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_cv_dc import run,PROBES,LIMIT,BOUND,resistance
from scripts.check_super_scanner_visual_ledger import measure as ledger
from scripts.check_len_adder_signal_reference import model_bytes,TL072_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
POT_SHA="d047669a5842cdf8012f3049fa108fd9f014f389ec47ba9c9c6710620082fab3"
POT_GIT="d7df42ee0140cf84af53627650ccd3deda9a0471"
TOTALS=(80000.,100000.,120000.)
POSITIONS=("low_ideal","low_20_ohm","mid","high_20_ohm","high_ideal")

def segments(total,position):
    bottom={"low_ideal":0.,"low_20_ohm":20.,"mid":total/2,"high_20_ohm":total-20.,"high_ideal":total}[position]
    return (total-bottom,bottom)

def reference(v1,v3,r1,r5):
    t1,b1=r1;t5,b5=r5
    parallel1=t1*b1/(t1+b1);parallel5=t5*b5/(t5+b5)
    i1=v1/(86600+parallel1);i5=(5*b5/(t5+b5))/(86600+parallel5)
    va=-100000*(i1*t1/(t1+b1)+v3/86600+i5)
    vb=-va-100000*i1*b1/(t1+b1)
    return (i1*parallel1,i5*86600,va,vb)

def deck(model,v1,v3,r1,r5):
    return ["Conditional original SCANNER pot bounds",f"Vcv1 cv1 0 {v1}",f"Vcv3 cv3 0 {v3}","Vref ref 0 5",
            "R2 cv1 cvw 86.6k","R4 cv3 minusA 86.6k",
            resistance("1top","minusB","cvw",r1[0]),resistance("1bottom","cvw","minusA",r1[1]),
            resistance("5top","ref","offsetw",r5[0]),resistance("5bottom","offsetw","0",r5[1]),
            "R6 offsetw minusA 86.6k","R7 ampA minusA 100k","R8 ampA minusB 100k","R9 scan_in minusB 100k",
            "Vplus vp 0 12","Vminus vn 0 -12","Xone 0 minusA vp vn ampA TL072","Xtwo 0 minusB vp vn scan_in TL072","Rload scan_in 0 100k",
            *model.strip().splitlines(),".op",".end"]

def measure(directory,tl072,document):
    if document.is_symlink() or not document.is_file():raise ValueError("Missing exact archived pot document")
    raw=document.read_bytes()
    if sha256(raw).hexdigest()!=POT_SHA or sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()!=POT_GIT:raise ValueError("Exact archived pot document differs")
    ledger(directory);model=translate_linear_poly(model_bytes(tl072,TL072_SHA));rows=[]
    # One pot varied at a time with the other fixed, plus all combined corner totals at midpoint.
    cases=[]
    for total,pos in itertools.product(TOTALS,POSITIONS):
        cases.extend(((total,pos,100000.,"mid"),(100000.,"mid",total,pos)))
    cases.extend((a,"mid",b,"mid")for a,b in itertools.product(TOTALS,repeat=2))
    cases=list(dict.fromkeys(cases));v1=3.;v3=-1.
    for t1,p1,t5,p5 in cases:
        r1=segments(t1,p1);r5=segments(t5,p5);want=reference(v1,v3,r1,r5)
        actual=run(deck(model,v1,v3,r1,r5));err=float(max(abs(np.asarray(actual["values"])-want)))
        guard=max(abs(want[2]),abs(want[3]))>BOUND
        rows.append({"R1_total_ohm":t1,"R1_electrical_condition":p1,"R5_total_ohm":t5,"R5_electrical_condition":p5,
                     "R1_segments_ohm":r1,"R5_segments_ohm":r5,"actual_V":actual["values"],"independent_V":want,
                     "max_error_V":err,"ideal_linear_interval_exceeded":guard,"pass":not guard and err<=LIMIT})
    variants={r["R5_total_ohm"]:r["independent_V"][3]for r in rows if r["R1_total_ohm"]==100000 and r["R1_electrical_condition"]=="mid" and r["R5_electrical_condition"]=="mid"}
    span=max(variants.values())-min(variants.values())
    if span<.1:raise ValueError("Pot tolerance sensitivity unexpectedly absent")
    return {"scope":"conditional_SCANNER_archived_pot_tolerance_and_residual_boundary_TL072_family_DC",
            "author_archived_P0915N_document_sha256":POT_SHA,"archived_P0915N_nominal_ohm":100000,"archived_standard_total_tolerance_fraction":.2,"archived_residual_max_ohm":20,
            "forced_CV1_CV3_V":[v1,v3],"forced_5V_reference":5.,"model_sha256":TL072_SHA,"probes":PROBES,"limit_V":LIMIT,
            "linear_interval_abs_V":BOUND,"cases":len(rows),"passes":sum(x["pass"]for x in rows),"rows":rows,
            "conditional_R5_midpoint_total_variation_output_span_V":span,
            "actual_shaft_angle_and_residual_mapping_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True);p.add_argument("--document",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl072,a.document),sort_keys=True,separators=(",",":"),allow_nan=False))
