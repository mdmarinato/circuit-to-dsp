"""Freeze exact 32 previously observed two-input/six-observation Bus Driver sources."""
import argparse
from hashlib import sha256
import itertools
import json
import math
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_bus_driver_host import joint_source,qualified_fits,harness,BASE,FACTOR,STATES,SOURCE_OHMS,OUT_PROBES,FREQS,LIMITS,IDLE_LIMIT
from scripts.check_len_bus_driver_nonimpulse import TONES

RECEIPTS={
 "len-bus-driver-fit-248.json":"efb97be7af743e6d7668d3f8ded34b6b88d9a6dbcaa81f11d539faaa7500e247",
 "len-bus-driver-holdout-249.json":"60cd0c81c901a485deafcc9dea08dbdc4dc45ec3d9026042fbc907496ca145ca",
 "len-bus-driver-host-251.json":"fa9b191a0fd5d86fcb992aac951c4461a4f650957a7ac2de8fbab618ed4b300b",
 "len-bus-driver-supply-254.json":"c360d9e94c750c543121bf4208f0a7fac50c31df8abb8f5cc1bc3bcef3e83801",
 "len-bus-driver-nonimpulse-255.json":"8f1cad0df945172005cbbc2118323ad8f1b6b152298924e815d3a0f032df73c3",
}
OUT=ROOT/"database/source-revision-audits/len-bus-driver-scoped-sources-330.json"
CASES=tuple(itertools.product((12,15),STATES,(False,True),SOURCE_OHMS))
METHODS=tuple(itertools.product(("JS","native"),("absolute","wire_relative")))

def digest(data):return sha256(data).hexdigest()
def key(row):return row["rail_v"],tuple(row["jack_patched"]),row["switch_closed"],row["source_ohm"]
def verified(name,root=ROOT):
    data=(root/"database/source-revision-audits"/name).read_bytes()
    if digest(data)!=RECEIPTS[name]:raise ValueError("Exact receipt differs: "+name)
    return json.loads(data)
def bound(v,limit):return type(v) in (float,int) and math.isfinite(v) and 0<=v<=limit

def build(frozen=None):
    receipts={n:verified(n) for n in RECEIPTS}
    basis=receipts["len-bus-driver-host-251.json"];sust=receipts["len-bus-driver-nonimpulse-255.json"];power=receipts["len-bus-driver-supply-254.json"]
    for r in (basis,sust):
        if r["base_rate"]!=BASE or r["factor"]!=FACTOR or tuple(r["limits_db_deg"])!=LIMITS or r["idle_limit_v"]!=IDLE_LIMIT or any(r[k] is not False for k in ("whole_circuit_DSP_qualified","actual_vendor_model_qualified")) or r["physical_fidelity"]!="not_run":
            raise ValueError("Signal scope differs.")
    if power["actual_power_qualified"] is not False or power["diode_drop_inferred"] is not False or power["whole_circuit_DSP_qualified"] is not False or basis["bus_interaction_qualified"] is not False:
        raise ValueError("Original power/bus limitations must remain.")
    hosts={key(v):v for v in basis["hosts"]};non={key(v):v for v in sust["hosts"]}
    if len(basis["hosts"])!=32 or len(sust["hosts"])!=32 or set(hosts)!=set(CASES) or set(non)!=set(CASES):
        raise ValueError("Incomplete fixed host populations.")
    if tuple(basis["frequency_hz"])!=FREQS or len(basis["results"])!=32*2*6*4 or len(sust["observations"])!=32*2*3*6:
        raise ValueError("Incomplete signal observations.")
    if frozen is None:
        fit=qualified_fits();host=harness();sources=None
    else:
        host=frozen["harness"];sources={key(v):v["source"] for v in frozen["profiles"]}
        if len(frozen["profiles"])!=32 or set(sources)!=set(CASES):raise ValueError("Frozen source population differs.")
    profiles=[]
    for config in CASES:
        rail,mask,closed,rs=config;h=hosts[config];n=non[config];identity=h["identities"]
        if h["delay_samples"]!=64 or h["terminal_alias_or_open_zero_exact"] is not True or h["JS_partition_peak"]!=0 or n["identities"]!=identity or n["native_reset_exact"] is not True or n["bus_terminal_relation_exact"] is not True:
            raise ValueError("Exact wire/reset/terminal gate differs.")
        rows=[v for v in basis["results"] if key(v)==config]
        expected={(d,p,impl,method) for d in (0,1) for p in OUT_PROBES for impl,method in METHODS}
        if len(rows)!=len(expected) or {(v["driver"],v["port"],v["implementation"],v["method"]) for v in rows}!=expected:raise ValueError("Incomplete basis gate population.")
        if any(v["observed"]!=len(FREQS) or v["passed"]!=len(FREQS) or v["refusals"] or
               (v["active"] and (not bound(v["max_db"],LIMITS[0]) or not bound(v["max_deg"],LIMITS[1]))) or
               (not v["active"] and not bound(v["max_idle_v"],IDLE_LIMIT)) for v in rows):
            raise ValueError("Basis signal gate failed.")
        observations=[v for v in sust["observations"] if key(v)==config]
        expected={(d,p,f) for d in (0,1) for p in OUT_PROBES for f in TONES[d]}
        if len(observations)!=len(expected) or {(v["driver"],v["port"],v["hz"]) for v in observations}!=expected:
            raise ValueError("Incomplete simultaneous gate population.")
        for v in observations:
            for impl,method in METHODS:
                q=v[impl+"_"+method]
                if q["pass"] is not True or (v["active"] and (not bound(q["db"],LIMITS[0]) or not bound(q["deg"],LIMITS[1]))) or (not v["active"] and not bound(q["idle_v"],IDLE_LIMIT)):
                    raise ValueError("Simultaneous signal gate failed.")
        source=joint_source(fit,rail,mask,closed,rs,BASE*FACTOR) if sources is None else sources[config]
        if digest(source.encode())!=identity["source_sha256"] or digest(host.encode())!=identity["harness_sha256"]:raise ValueError("Exact source/harness differs.")
        profiles.append({"rail_v":rail,"jack_patched":mask,"switch_closed":closed,"source_ohm":rs,"source":source,
            "original_identity":identity,"active_multitone":sum(v["active"] for v in observations),"idle_multitone":sum(not v["active"] for v in observations)})
    return {"scope":"exact_frozen_bus_driver_translated_signal_sources_not_new_execution","receipt_sha256":RECEIPTS,
            "base_rate":BASE,"factor":FACTOR,"latency_samples":64,"ports":OUT_PROBES,"harness":host,
            "profiles":profiles,"whole_circuit_DSP_qualified":False,"actual_vendor_model_qualified":False,
            "actual_power_qualified":False,"bus_interaction_qualified":False,"physical_fidelity":"not_run"}

def encoded(frozen=None):return (json.dumps(build(frozen),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true");a=p.parse_args()
    data=encoded(json.loads(OUT.read_bytes()) if a.check else None)
    if a.check:
        if data!=OUT.read_bytes():raise SystemExit("Frozen fixed Bus Driver sources differ.")
    else:OUT.write_bytes(data)
    print("32 exact fixed Bus Driver source identities verified; power/bus physical refusals remain.")
