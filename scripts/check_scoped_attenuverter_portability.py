"""Original-compiler sample witnesses for the exact frozen dual signal profiles."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.build_scoped_attenuverter_sources import OUT,encoded,profile_key,BASE,FACTOR
from scripts.check_len_attenuverter_host import N
from scripts.check_len_adder_host import native_render
from scripts.check_native_polyphase_host import native_executable

SOURCE_SHA="9064dad8265552ec0a5aade09b8d903cf8f77dacd1468a44acfe9aa067a1447b"
WITNESS_SHA="033a8abaccf3a9c44ee234c0f5787b4356cfab12590254cbd9d8b05e67cd1c32"
DEST=ROOT/"database/source-revision-audits/len-attenuverter-scoped-portability-315.json"

def trace(v):return sha256(np.asarray(v,dtype="<f8").tobytes()).hexdigest()

def stimulus():
    n=np.arange(N,dtype=np.int64)
    return np.column_stack([((n*3)%127-63)/1024,((n*5+17)%127-63)/1024])

def capture(exe,mask):
    basis=[];wire=[]
    for d in range(2):
        x=np.zeros((N,2));x[0,d]=1.
        a=native_render(exe,x);b=native_render(exe,x,wire=True)
        if a.shape!=(N,2) or b.shape!=a.shape or not np.array_equal(a,native_render(exe,x)):
            raise ValueError("Basis shape or reset differs.")
        if not np.array_equal(b[:,0],b[:,1]) or any(np.argmax(abs(b[:,i]))!=64 for i in range(2)):
            raise ValueError("Exact two-output wire delay differs.")
        if not mask[d] and np.any(a!=0):raise ValueError("Disconnected input contributed to signal.")
        basis.append(trace(a));wire.append(trace(b))
    x=stimulus();y=native_render(exe,x)
    if y.shape!=(N,2) or not np.array_equal(y,native_render(exe,x)):raise ValueError("Simultaneous reset differs.")
    return {"basis_output_sha256":basis,"basis_wire_sha256":wire,"dyadic_input_sha256":trace(x),
            "dyadic_output_sha256":trace(y),"frames":N,"reset_exact":True}

def source_bank():
    data=OUT.read_bytes();frozen=json.loads(data)
    if sha256(data).hexdigest()!=SOURCE_SHA or encoded(frozen)!=data:
        raise ValueError("Frozen source receipt differs.")
    return frozen

def witness_bank():
    data=DEST.read_bytes();receipt=json.loads(data)
    if sha256(data).hexdigest()!=WITNESS_SHA or receipt["source_receipt_sha256"]!=SOURCE_SHA:
        raise ValueError("Exact portability receipt differs.")
    originals={profile_key(v):v["original_identity"] for v in source_bank()["profiles"]}
    rows={profile_key(v):v for v in receipt["profiles"]}
    if len(receipt["profiles"])!=48 or set(rows)!=set(originals) or any(rows[k]["original_identity"]!=v for k,v in originals.items()):
        raise ValueError("Portability witness population differs.")
    return rows

def qualify(exe,actual,profile):
    expected=profile["original_identity"]
    if set(actual)!=set(expected) or any(actual[k]!=v for k,v in expected.items() if k!="compiler"):
        raise ValueError("Exact generated source and host identities differ.")
    if not isinstance(actual["compiler"],str) or not actual["compiler"]:raise ValueError("Missing actual compiler identity.")
    witness=capture(exe,tuple(profile["mask"]))
    reference=witness_bank()[profile_key(profile)]
    if reference["original_identity"]!=expected or witness!=reference["trace_witness"]:
        raise ValueError("Actual compiled trace differs from frozen witness.")
    return {"mode":"original_compiler_exact_witness" if actual["compiler"]==expected["compiler"] else "alternate_compiler_exact_witness",
            "original_compiler":expected["compiler"],"actual_compiler":actual["compiler"],"witness_sha256":WITNESS_SHA,
            "trace_witness":witness}

def measure():
    bank=source_bank();rows=[]
    for v in bank["profiles"]:
        rail,mask,fractions=profile_key(v)
        with native_executable(v["source"],BASE*FACTOR,harness=bank["harness"]) as (exe,actual):
            if actual!=v["original_identity"]:raise ValueError("Witness requires exact original compiler and source.")
            witness=capture(exe,mask)
        rows.append({"rail_v":rail,"mask":mask,"gain_fraction":fractions,"original_identity":actual,"trace_witness":witness})
    return {"scope":"actual_original_compiler_exact_trace_witness_fixed_translated_signal_only","source_receipt_sha256":SOURCE_SHA,
            "base_rate":BASE,"factor":FACTOR,"latency_samples":64,"profiles":rows,"whole_circuit_DSP_qualified":False,
            "actual_reference_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);args=p.parse_args()
    data=json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    args.out.write_text(data);print("48 original-compiler exact two-input trace witnesses captured.")
