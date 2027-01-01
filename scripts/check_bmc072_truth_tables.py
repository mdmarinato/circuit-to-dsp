"""Replay all six original author truth tables separately against two-level Boolean logic."""
import argparse
import itertools
import json
import re
import subprocess
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc072_intake import pinned
PAIRS=(("AND","NAND"),("OR","NOR"),("XOR","XNOR"))
def gate(kind,a,b):
    n=int(a)+int(b)
    return {"AND":int(n==2),"OR":int(n>0),"XOR":int(n==1),
            "NAND":int(n!=2),"NOR":int(n==0),"XNOR":int(n!=1)}[kind]
def predict(kind,values):
    a,b,c,d=values
    x=gate(kind,a,b);y=gate(kind,c,d)
    return [x,y,gate(kind,x,y)]
def measure(directory):
    pinned(directory)
    t=subprocess.check_output(["pdftotext","-f","2","-l","2","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True)
    lines=[list(map(int,l.split()))for l in t.splitlines()if re.fullmatch(r"\s*[01](?:\s+[01]){13}\s*",l)]
    if len(lines)!=48:raise ValueError("Source table row count differs")
    rows=[]
    for group,pair in enumerate(PAIRS):
        group_rows=lines[group*16:(group+1)*16]
        for k,kind in enumerate(pair):
            seen=set()
            for line in group_rows:
                v=line[k*7:k*7+4];actual=line[k*7+4:k*7+7]
                if tuple(v)in seen:raise ValueError("Duplicate source row")
                seen.add(tuple(v));want=predict(kind,v)
                rows.append({"population":kind,"input_bits":v,"original_output_bits":actual,"independent_output_bits":want,
                             "matching_outputs":sum(a==b for a,b in zip(actual,want)),"exact_row":actual==want})
            if seen!=set(itertools.product((0,1),repeat=4)):raise ValueError("Incomplete source table population")
    return {"scope":"BMC072_all_six_original_author_boolean_truth_tables_three_outputs",
            "rows":rows,"exact_rows":sum(q["exact_row"]for q in rows),"matching_output_bits":sum(q["matching_outputs"]for q in rows),
            "total_output_bits":len(rows)*3,
            "actual_logic_chip_population_analog_threshold_and_timing_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
