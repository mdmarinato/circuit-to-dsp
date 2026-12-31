"""Freeze exact two fixed independent low-pass profiles, not a complete device."""
import argparse
from hashlib import sha256
import itertools
import json
import math
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_direct_causal import selected,source,harness,BASE,FACTOR,LIMITS,IDLE
from scripts.check_len_filter2_causal_holdout import TONES,SETTLE
RECEIPTS={
    "len-filter2-drc-354.json":"c7f66ddeb82633b564d7043c45dbe5548b1bf031ceda277f424036ebc6ce4ce8",
    "len-filter2-direct-discrete-fit-365.json":"e62e3470cec17015e160700d4196eaa5a36cc13f67731d2bab1e73d688cc75ea",
    "len-filter2-direct-causal-366.json":"49fbc9d29ee5023e0bc4b49180f6681be566266df4ecdfc9e91a2b3aa26671ae",
    "len-filter2-causal-settle-367.json":"1262541e57cbdc28413f743a7db13c62a602d6f69545c2b8b8d84300083ca23f",
    "len-filter2-causal-holdout-368.json":"ac4a2fdb6d8d6c0c99fb1eadd1e1ad3e1b45f70e7e3144de1c3440e59b25fc4f",
}
OUT=ROOT/"database/source-revision-audits/len-filter2-scoped-sources-369.json"
CASES=(.2,.8)
def digest(data):return sha256(data).hexdigest()
def verified(name):
    data=(ROOT/"database/source-revision-audits"/name).read_bytes()
    if digest(data)!=RECEIPTS[name]:raise ValueError("Exact receipt differs: "+name)
    return json.loads(data)
def bound(v,limit):return type(v) in (int,float) and math.isfinite(v) and 0<=v<=limit
def observed(rows,tones,q,require_pass):
    selected_rows=[v for v in rows if v["Q_resistance_fraction"]==q]
    expected={(d,j,f) for d,j in itertools.product((1,2),repeat=2) for f in tones[d-1]}
    if len(selected_rows)!=8 or {(v["driver"],v["output"],v["hz"]) for v in selected_rows}!=expected:
        raise ValueError("Incomplete fixed signal observations.")
    failures=0
    for v in selected_rows:
        if v["active"] is not (v["driver"]==v["output"]):raise ValueError("Changed active route.")
        for host in ("JS","native"):
            m=v[host]
            result=(bound(m["db"],LIMITS[0]) and bound(m["deg"],LIMITS[1])) if v["active"] else bound(m["idle_v"],IDLE)
            if m["pass"] is not result or (require_pass and not result):raise ValueError("Measured gate differs.")
            failures+=not result
    return failures
def build(frozen=None):
    for n in RECEIPTS:verified(n)
    base=verified("len-filter2-direct-causal-366.json")
    settle=verified("len-filter2-causal-settle-367.json")
    hold=verified("len-filter2-causal-holdout-368.json")
    new=hold["result"];extended=settle["extended"][-1]
    if hold["original_refusals_retained"] is not True or settle["original_refusals_retained"] is not True:
        raise ValueError("Original refusals must remain.")
    for r in (base,extended,new):
        if (r["base_rate"],r["factor"],r["latency_samples"])!=(BASE,FACTOR,64) or r["whole_circuit_DSP_qualified"] is not False or r["physical_fidelity"]!="not_run":
            raise ValueError("Signal scope differs.")
        if len(r["hosts"])!=2 or {v["Q_resistance_fraction"] for v in r["hosts"]}!=set(CASES) or len(r["observations"])!=16:
            raise ValueError("Incomplete host population.")
    if new["settle_samples"]!=SETTLE or extended["settle_samples"]!=SETTLE or base["settle_samples"]>=SETTLE:
        raise ValueError("Original and extended settling differ.")
    if new["tones_hz"]!=[list(v) for v in TONES] or {v for p in TONES for v in p}&{v for p in base["tones_hz"] for v in p}:
        raise ValueError("Independent holdout differs.")
    if frozen is None:
        host=harness();fits=selected();texts={q:source(fits,q) for q in CASES}
    else:
        host=frozen["harness"];texts={p["Q_resistance_fraction"]:p["source"] for p in frozen["profiles"]}
        if len(frozen["profiles"])!=2 or set(texts)!=set(CASES):raise ValueError("Frozen population differs.")
    profiles=[];refused=0
    for q in CASES:
        identities=[]
        for r in (base,extended,new):
            h=next(v for v in r["hosts"] if v["Q_resistance_fraction"]==q)
            if h["reset_and_partition_exact"] is not True:raise ValueError("Host reset gate differs.")
            identities.append(h["identity"])
        identity=identities[0]
        if any(v!=identity for v in identities) or digest(texts[q].encode())!=identity["source_sha256"] or digest(host.encode())!=identity["harness_sha256"]:
            raise ValueError("Exact source/harness differs.")
        failures=observed(base["observations"],base["tones_hz"],q,False);refused+=failures
        observed(extended["observations"],base["tones_hz"],q,True)
        observed(new["observations"],TONES,q,True)
        profiles.append({"Q_resistance_fraction":q,"source":texts[q],"original_identity":identity,"original_short_settle_refusals":failures})
    if refused!=8:raise ValueError("Original short-settle refusals differ.")
    return {"scope":"exact_frozen_fixed_filter2_lowpass_translated_signal_sources_only","receipt_sha256":RECEIPTS,
        "base_rate":BASE,"factor":FACTOR,"latency_samples":64,"observed_settle_samples":SETTLE,
        "mode":"lp","frequency_resistance_fraction":.8,"input_gain_resistance_fraction":.25,"source_ohm":1000,
        "load_ohm":100000,"rail_v":12,"jack_patched":[True,True],"harness":host,"profiles":profiles,
        "whole_circuit_DSP_qualified":False,"actual_vendor_model_qualified":False,
        "short_settle_qualified":False,"physical_fidelity":"not_run"}
def encoded(frozen=None):return (json.dumps(build(frozen),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true");a=p.parse_args()
    if a.check:
        if encoded(json.loads(OUT.read_bytes()))!=OUT.read_bytes():raise SystemExit("Frozen fixed Filter2 sources differ.")
    else:OUT.write_bytes(encoded())
    print("Two exact fixed low-pass source identities; original short-settle refusals retained.")
