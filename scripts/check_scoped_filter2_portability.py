"""Capture original compiler exact numeric trace identity for two fixed Filter2 profiles."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.build_scoped_filter2_sources import OUT,encoded,BASE,FACTOR
from scripts.check_len_adder_host import native_render
from scripts.check_native_polyphase_host import native_executable
SOURCE_SHA="e0aa705012fc89f96f7fe90f59006721769b70192753fdf04b59c60d62ad744f"
DEST=ROOT/"database/source-revision-audits/len-filter2-scoped-portability-370.json"
WITNESS_SHA="fe779b16b20418179d681cdbfa5cc4180632f3d2052655e2c2cbbfbeabec18e4"
FRAMES=4096
def trace(x):return sha256(np.asarray(x,dtype="<f8").tobytes()).hexdigest()
def bank():
    raw=OUT.read_bytes();r=json.loads(raw)
    if sha256(raw).hexdigest()!=SOURCE_SHA or encoded(r)!=raw:raise ValueError("Exact source bank differs.")
    return r
def stimulus():
    n=np.arange(FRAMES,dtype=np.int64)
    return np.column_stack((((n*3)%127-63)/1024,((n*5+17)%127-63)/1024))
def capture(exe):
    bases=[];wires=[]
    for d in (0,1):
        x=np.zeros((FRAMES,2));x[0,d]=.0625
        y=native_render(exe,x);w=native_render(exe,x,wire=True)
        if not np.array_equal(y,native_render(exe,x)) or np.any(y[:,1-d]!=0) or not np.any(y[:,d]!=0):
            raise ValueError("Exact independent basis/reset differs.")
        if np.argmax(abs(w[:,0]))!=64 or not np.array_equal(w[:,0],w[:,1]):
            raise ValueError("Wire harness delay/alias differs.")
        bases.append(trace(y));wires.append(trace(w))
    x=stimulus();y=native_render(exe,x)
    if not np.array_equal(y,native_render(exe,x)):raise ValueError("Exact repeat differs.")
    return {"frames":FRAMES,"basis_output_sha256":bases,"basis_wire_sha256":wires,
            "dyadic_input_sha256":trace(x),"dyadic_output_sha256":trace(y),
            "independent_basis_exact":True,"reset_exact":True}
def witness_bank():
    raw=DEST.read_bytes();r=json.loads(raw)
    if sha256(raw).hexdigest()!=WITNESS_SHA or r["source_receipt_sha256"]!=SOURCE_SHA:
        raise ValueError("Exact witness differs.")
    expected={p["Q_resistance_fraction"]:p["original_identity"] for p in bank()["profiles"]}
    rows={p["Q_resistance_fraction"]:p for p in r["profiles"]}
    if len(r["profiles"])!=2 or set(rows)!=set(expected) or any(rows[q]["original_identity"]!=v for q,v in expected.items()):
        raise ValueError("Witness population differs.")
    return rows
def qualify(exe,actual,profile):
    original=profile["original_identity"]
    if set(actual)!=set(original) or any(actual[k]!=v for k,v in original.items() if k!="compiler"):
        raise ValueError("Exact source/generated/host identity differs.")
    if not isinstance(actual["compiler"],str) or not actual["compiler"]:
        raise ValueError("Missing actual compiler identity.")
    ref=witness_bank()[profile["Q_resistance_fraction"]]
    if ref["original_identity"]!=original or capture(exe)!=ref["trace_witness"]:
        raise ValueError("Actual compiled trace differs from frozen witness.")
    return {"mode":"original_compiler_exact_witness" if actual["compiler"]==original["compiler"] else "alternate_compiler_exact_witness",
            "actual_compiler":actual["compiler"],"original_compiler":original["compiler"],"witness_sha256":WITNESS_SHA}
def measure():
    b=bank();rows=[]
    for p in b["profiles"]:
        with native_executable(p["source"],BASE*FACTOR,harness=b["harness"]) as (exe,actual):
            if actual!=p["original_identity"]:raise ValueError("Exact original compiler required.")
            w=capture(exe)
        rows.append({"Q_resistance_fraction":p["Q_resistance_fraction"],"original_identity":actual,"trace_witness":w})
    return {"scope":"actual_original_compiler_exact_fixed_filter2_trace_witness_not_analog_gate",
        "source_receipt_sha256":SOURCE_SHA,"base_rate":BASE,"factor":FACTOR,"latency_samples":64,"profiles":rows,
        "whole_circuit_DSP_qualified":False,"short_settle_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    a.out.write_text(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n")
    print("Two exact original-compiler Filter2 trace witnesses captured.")
