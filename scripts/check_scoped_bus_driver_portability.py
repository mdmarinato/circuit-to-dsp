"""Actual original-compiler exact traces for fixed two-input/six-observation host."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.build_scoped_bus_driver_sources import OUT,encoded,key,BASE,FACTOR
from scripts.check_len_bus_driver_host import alias_check,WIRE_ROUTES,N
from scripts.check_len_buff_mult_host import native_render
from scripts.check_native_polyphase_host import native_executable

SOURCE_SHA="bb341f8ef0b45594b0583dbe7c696e3c26cc4bac790b6e7e6dbfa5d079c42a4e"
WITNESS_SHA="c8230af244e9294b65825c0753ebfe66231ee9282ae795b84cb0f8c3228bb7fc"
DEST=ROOT/"database/source-revision-audits/len-bus-driver-scoped-portability-331.json"
def trace(v):return sha256(np.asarray(v,dtype="<f8").tobytes()).hexdigest()
def stimulus():
    n=np.arange(N,dtype=np.int64);return np.column_stack([((n*3)%127-63)/1024,((n*5+17)%127-63)/1024])
def source_bank():
    raw=OUT.read_bytes();r=json.loads(raw)
    if sha256(raw).hexdigest()!=SOURCE_SHA or encoded(r)!=raw:raise ValueError("Frozen exact Bus Driver source differs.")
    return r
def capture(exe,mask,closed):
    bases=[];wires=[]
    for d in (0,1):
        x=np.zeros((N,2));x[0,d]=1.;a=native_render(exe,x);b=native_render(exe,x,wire=True)
        if not np.array_equal(a,native_render(exe,x)) or not alias_check(a,closed) or (not mask[d] and np.any(a!=0)):
            raise ValueError("Basis reset, disconnected input or terminal relation differs.")
        for j,route in enumerate(WIRE_ROUTES):
            if route==d:
                if np.argmax(abs(b[:,j]))!=64:raise ValueError("Wire latency differs.")
            elif np.any(b[:,j]!=0):raise ValueError("Wrong wire route.")
        bases.append(trace(a));wires.append(trace(b))
    x=stimulus();y=native_render(exe,x)
    if not np.array_equal(y,native_render(exe,x)) or not alias_check(y,closed):raise ValueError("Joint reset or terminal relation differs.")
    return {"basis_output_sha256":bases,"basis_wire_sha256":wires,"dyadic_input_sha256":trace(x),
            "dyadic_output_sha256":trace(y),"frames":N,"reset_exact":True,"terminal_relation_exact":True}
def witness_bank():
    raw=DEST.read_bytes();r=json.loads(raw)
    if sha256(raw).hexdigest()!=WITNESS_SHA or r["source_receipt_sha256"]!=SOURCE_SHA:
        raise ValueError("Exact Bus Driver witness differs.")
    original={key(v):v["original_identity"] for v in source_bank()["profiles"]}
    rows={key(v):v for v in r["profiles"]}
    if len(r["profiles"])!=32 or set(rows)!=set(original) or any(rows[k]["original_identity"]!=v for k,v in original.items()):
        raise ValueError("Witness population differs.")
    return rows
def qualify(exe,actual,profile):
    expected=profile["original_identity"]
    if set(actual)!=set(expected) or any(actual[k]!=v for k,v in expected.items() if k!="compiler"):
        raise ValueError("Exact generated code and host identities differ.")
    if not isinstance(actual["compiler"],str) or not actual["compiler"]:raise ValueError("Missing actual compiler identity.")
    _,mask,closed,_=key(profile);w=capture(exe,mask,closed);reference=witness_bank()[key(profile)]
    if reference["original_identity"]!=expected or w!=reference["trace_witness"]:
        raise ValueError("Actual compiled trace differs from frozen witness.")
    return {"mode":"original_compiler_exact_witness" if actual["compiler"]==expected["compiler"] else "alternate_compiler_exact_witness",
            "actual_compiler":actual["compiler"],"original_compiler":expected["compiler"],"witness_sha256":WITNESS_SHA,"trace_witness":w}
def measure():
    bank=source_bank();rows=[]
    for v in bank["profiles"]:
        rail,mask,closed,rs=key(v)
        with native_executable(v["source"],BASE*FACTOR,harness=bank["harness"]) as (exe,actual):
            if actual!=v["original_identity"]:raise ValueError("Exact original compiler required.")
            w=capture(exe,mask,closed)
        rows.append({"rail_v":rail,"jack_patched":mask,"switch_closed":closed,"source_ohm":rs,
                     "original_identity":actual,"trace_witness":w})
    return {"scope":"actual_original_compiler_exact_trace_witness_bus_driver_translated_signal_only",
            "source_receipt_sha256":SOURCE_SHA,"base_rate":BASE,"factor":FACTOR,"latency_samples":64,
            "profiles":rows,"whole_circuit_DSP_qualified":False,"actual_power_qualified":False,
            "bus_interaction_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    a.out.write_text(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n")
    print("32 exact original compiler two-input/six-observation trace witnesses captured.")
