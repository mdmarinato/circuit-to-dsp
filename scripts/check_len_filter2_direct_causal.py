"""Actual causal 48k/8x JS/native candidate for four selected low-pass conditions."""
import argparse,json
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_discrete import sos
from scripts.check_len_filter2_direct_discrete_fit import LIMITS
from scripts.check_len_filter2_joint_finite import finite_deck
from scripts.check_len_filter2_switch import measure as switch_review
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
from scripts.check_len_attenuverter_host import harness,js_render,BASE,FACTOR
from scripts.check_len_adder_host import js_compile,native_render
from scripts.check_native_polyphase_host import native_executable
from scripts.check_oversampled_host_fidelity import partition
RECEIPT_SHA="e62e3470cec17015e160700d4196eaa5a36cc13f67731d2bab1e73d688cc75ea"
TONES=((230,18730),(670,16330))
AMPS=(.025,.015)
PHASES=(.29,-.37)
SETTLE=12000
WINDOW=4800
IDLE=1e-8
def selected():
    raw=(ROOT/"database/source-revision-audits/len-filter2-direct-discrete-fit-365.json").read_bytes()
    if sha256(raw).hexdigest()!=RECEIPT_SHA:raise ValueError("Exact direct-fit receipt differs.")
    r=json.loads(raw);rows=[v for v in r["rows"] if v["rate_hz"]==BASE*FACTOR and v["order"]==[5,6] and v["two_holdouts_pass"] is True]
    result={(v["channel"],v["mode"],v["frequency_resistance_fraction"],v["Q_resistance_fraction"]):v["fit"] for v in rows}
    if set(result)!={(c,"lp",.8,q) for c in (1,2) for q in (.2,.8)} or len(rows)!=4:
        raise ValueError("Exact four admitted mathematical conditions differ.")
    return result
def source(fits,q):
    lines=["// Fixed independent patched-input low-pass signal approximation; not full filter.","fun route(x1:real,x2:real) {"]
    for c in (1,2):
        for i in range(3):lines += [f"  mem d{c}_{i}a;",f"  mem d{c}_{i}b;"]
        prev=f"x{c}"
        for i,sec in enumerate(sos(fits[(c,"lp",.8,q)],BASE*FACTOR)):
            b0,b1,b2,_,a1,a2=sec;y=f"y{c}_{i}";d=f"d{c}_{i}"
            lines += [f"  val {y} = {b0:.17e} * {prev} + {d}a;",
                      f"  {d}a = {b1:.17e} * {prev} - {a1:.17e} * {y} + {d}b;",
                      f"  {d}b = {b2:.17e} * {prev} - {a2:.17e} * {y};"]
            prev=y
    return "\n".join(lines+["  return (y1_2,y2_2);","}","fun process(x:real):real { val (a,b)=route(x,0.0); return a; }",
        "fun noteOn(note:int, velocity:int, channel:int) {}","fun noteOff(note:int, channel:int) {}","fun controlChange(control:int, value:int, channel:int) {}"])+"\n"
def stimulus():
    t=np.arange(SETTLE+WINDOW)/BASE
    return np.column_stack([sum(a*np.sin(2*np.pi*f*t+p) for a,f,p in zip(AMPS,fs,PHASES)) for fs in TONES])
def verdict(v,target,active):
    if not active:
        idle=float(max(abs(v),abs(target)));return {"idle_v":idle,"pass":idle<=IDLE}
    if min(abs(v),abs(target))<1e-15:return {"pass":False,"reason":"near-zero ratio"}
    r=v/target;db=float(abs(20*np.log10(abs(r))));deg=float(abs(np.angle(r,deg=True)))
    return {"db":db,"deg":deg,"pass":db<=LIMITS[0] and deg<=LIMITS[1]}
def measure(directory,model_path):
    switch_review(directory);model=translate_linear_poly(model_bytes(model_path,TL074_SHA));fits=selected();freq=sorted(f for fs in TONES for f in fs)
    configs=(.2,.8)
    refs=ac_responses({f"{i}-{d}":finite_deck(model,(True,True),d,(("lp",.8,q,.25),("lp",.8,q,.25)),1000,100000,12)
                       for i,q in enumerate(configs) for d in (0,1)},freq,probes=("out1","out2"))
    x=stimulus();t=np.arange(SETTLE,SETTLE+WINDOW);w=np.exp(-2j*np.pi*np.outer(np.asarray(freq)/BASE,t))/WINDOW;drive=w@x[SETTLE:]
    hosts=[];rows=[]
    for i,q in enumerate(configs):
        s=source(fits,q);code=js_compile(s)
        with native_executable(s,BASE*FACTOR,harness=harness()) as (exe,identity):
            js=js_render(code,x);native=native_render(exe,x)
            if not np.array_equal(native,native_render(exe,x)) or not np.array_equal(js,js_render(code,x,partition(len(x)))):
                raise ValueError("Reset/block continuity differs.")
        hosts.append({"Q_resistance_fraction":q,"identity":identity,"JS_native_peak_v":float(np.max(abs(js-native))),"reset_and_partition_exact":True})
        for d,fs in enumerate(TONES):
            ref=np.asarray(refs[f"{i}-{d}"])
            for f in fs:
                k=freq.index(f);a=drive[k,d]
                if abs(a)<.007 or abs(drive[k,1-d])>1e-12:raise ValueError("Independent tone missing.")
                for j in range(2):
                    row={"Q_resistance_fraction":q,"driver":d+1,"output":j+1,"hz":f,"active":d==j}
                    for name,y in (("JS",js),("native",native)):
                        coeff=w@y[SETTLE:]
                        z=coeff[k,j]/a*np.exp(2j*np.pi*f*64/BASE)
                        row[name]=verdict(z,ref[k,j],d==j)
                    rows.append(row)
    return {"scope":"actual_causal_fixed_four_lowpass_conditions_translated_signal_only","direct_fit_receipt_sha256":RECEIPT_SHA,
            "base_rate":BASE,"factor":FACTOR,"latency_samples":64,"tones_hz":TONES,"amplitudes_v":AMPS,
            "settle_samples":SETTLE,"window_samples":WINDOW,"hosts":hosts,"observations":rows,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
