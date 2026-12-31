"""Capture exact basis/wire and bounded multichannel witnesses from pinned compiler."""
import json
from hashlib import sha256
from pathlib import Path
import sys
import itertools
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.export_scoped_adder import select,BASE,FACTOR,BOUNDARIES
from scripts.check_len_adder_host import native_render,N
from scripts.check_native_polyphase_host import native_executable


def trace_hash(v):
    return sha256(np.asarray(v,dtype="<f8").tobytes()).hexdigest()


def stimulus():
    # Exact dyadic bounded input, independently sequenced across six channels;
    # avoids cross-platform transcendental input differences.
    n=np.arange(2048,dtype=np.int64)
    x=np.column_stack([((n*(2*k+3)+k*17)%127-63)/1024 for k in range(6)])
    return x.astype(np.float64)


def capture(exe):
    basis=[];wire=[]
    for d in range(6):
        x=np.zeros((N,6));x[0,d]=1.
        a=native_render(exe,x);b=native_render(exe,x,wire=True)
        if not np.array_equal(a,native_render(exe,x)) or np.any(a[:,1-d//3]!=0) or np.argmax(abs(b[:,d//3]))!=64:
            raise ValueError("Basis route/reset/wire evidence differs.")
        basis.append(trace_hash(a));wire.append(trace_hash(b))
    x=stimulus();y=native_render(exe,x)
    if not np.array_equal(y,native_render(exe,x)):raise ValueError("Bounded multichannel reset differs.")
    return {"basis_output_sha256":basis,"basis_wire_sha256":wire,
            "multichannel_input_sha256":trace_hash(x),"multichannel_output_sha256":trace_hash(y),
            "frames":N,"reset_exact":True}


def measure():
    rows=[];harnesses=set()
    for rail,boundary in itertools.product((12,15),BOUNDARIES):
        src,host,expected,_=select(rail,boundary,recompute=True)
        with native_executable(src,BASE*FACTOR,harness=host) as (exe,actual):
            if actual!=expected:raise ValueError("Portability reference requires original pinned compiler identity.")
            witness=capture(exe)
        harnesses.add(host)
        rows.append({"rail_v":rail,"boundary":boundary,"source":src,"original_identity":expected,
                     "exact_trace_witness":witness})
    if len(harnesses)!=1:raise ValueError("Expected exact common harness.")
    return {"scope":"exact_pinned_compiler_scoped_adder_source_and_actual_sample_witness",
            "input_channels":6,"output_channels":2,"rate_hz":BASE,"factor":FACTOR,
            "harness":next(iter(harnesses)),"profiles":rows,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":print(json.dumps(measure(),indent=2,allow_nan=False))
