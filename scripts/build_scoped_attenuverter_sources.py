"""Freeze only the exact 48 already observed minimax translated-signal profiles.

No new circuit inference, original vendor model, DC reference or physical claim.
"""
import argparse
from hashlib import sha256
import itertools
import json
from pathlib import Path
import math
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_attenuverter_discrete import joint_source,FRACTIONS,qualified_fits
from scripts.check_len_attenuverter_host import harness,BASE,FACTOR,FREQS,MINIMAX_HOLDOUT,LIMITS,IDLE_LIMIT

RECEIPTS={
    "len-attenuverter-signal-fit-233.json":"982bd16b77dd9819fa91618115a873b504455f90eea394b830c3830b019ca8ae",
    "len-attenuverter-mask-holdout-234.json":"416a3b00764b64f57e78cb73401fbb4ec3ce74afce2bc4176f7e8a4fd8a26677",
    "len-attenuverter-mapping-242.json":"a04ead67ce94d10d9ea3a51bc8690c0a2f2ae55a911edc013c92d81f110149a8",
    "len-attenuverter-minimax-host-243.json":"a0df932a0186fa4fd44f66c9fd4fbc38ec563ee1dc4261d16902a5ed155bba30",
}
OUT=ROOT/"database/source-revision-audits/len-attenuverter-scoped-sources-314.json"
GATES=("JS_absolute","native_absolute","JS_wire_relative","native_wire_relative")
GRID=tuple(sorted(FREQS+MINIMAX_HOLDOUT))
CASES=tuple(itertools.product((12,15),itertools.product((False,True),repeat=3),FRACTIONS))

def verified(name,root=ROOT):
    data=(root/"database/source-revision-audits"/name).read_bytes()
    if sha256(data).hexdigest()!=RECEIPTS[name]:raise ValueError("Exact receipt differs: "+name)
    return json.loads(data)

def profile_key(row):
    return row["rail_v"],tuple(row["mask"]),tuple(row["gain_fraction"])

def bounded(v,limit):
    return type(v) in (float,int) and math.isfinite(v) and 0<=v<=limit

def build(frozen=None):
    evidence={name:verified(name) for name in RECEIPTS}
    receipt=evidence["len-attenuverter-minimax-host-243.json"]
    if (receipt["mapping"]!="minimax_20k_8x" or receipt["base_rate"]!=BASE or receipt["factor"]!=FACTOR
        or tuple(receipt["frequency_hz"])!=GRID or tuple(receipt["limits_db_deg"])!=LIMITS
        or receipt["idle_limit_v"]!=IDLE_LIMIT or receipt["smoke_only"] is not False
        or any(receipt[k] is not False for k in ("whole_circuit_DSP_qualified","actual_reference_qualified","original_vendor_model_qualified"))
        or receipt["physical_fidelity"]!="not_run"):
        raise ValueError("Exact translated-signal scope differs.")
    hosts={profile_key(v):v for v in receipt["hosts"]}
    if len(receipt["hosts"])!=48 or set(hosts)!=set(CASES):raise ValueError("Incomplete host population.")
    if len(receipt["observations"])!=48*2*2*len(GRID):raise ValueError("Incomplete observation population.")
    if frozen is None:
        fit=qualified_fits();host=harness();sources=None
    else:
        host=frozen["harness"];sources={profile_key(v):v["source"] for v in frozen["profiles"]}
        if len(frozen["profiles"])!=48 or set(sources)!=set(CASES):raise ValueError("Frozen profile population differs.")
    profiles=[]
    for rail,mask,fractions in CASES:
        key=rail,mask,fractions;v=hosts[key];identity=v["identities"]
        rows=[x for x in receipt["observations"] if profile_key(x)==key]
        expected=set(itertools.product((1,2),(1,2),GRID))
        if len(rows)!=len(expected) or {(x["driver"],x["output"],x["hz"]) for x in rows}!=expected:
            raise ValueError("Incomplete two-input/two-output witness.")
        if v["extra_latency_samples"]!=64 or v["JS_partition_peak"]!=0:
            raise ValueError("Exact causal host gate differs.")
        for x in rows:
            if x["active"] is True:
                if any(x[g]["pass"] is not True or len(x[g]["error_db_deg"])!=2 or
                       not all(bounded(a,b) for a,b in zip(x[g]["error_db_deg"],LIMITS)) for g in GATES):
                    raise ValueError("Active signal gate not admitted.")
            elif x["active"] is False:
                if x["JS_pass"] is not True or x["native_pass"] is not True or any(not bounded(x[k],IDLE_LIMIT) for k in
                       ("reference_abs_v","JS_idle_v","native_idle_v")):raise ValueError("Idle signal gate not admitted.")
            else:raise ValueError("Invalid active/idle designation.")
        source=joint_source(fit,rail,mask,fractions,BASE*FACTOR,mapping="minimax_20k_8x") if sources is None else sources[key]
        if sha256(source.encode()).hexdigest()!=identity["source_sha256"] or sha256(host.encode()).hexdigest()!=identity["harness_sha256"]:
            raise ValueError("Generated source/harness differs from original observed host.")
        profiles.append({"rail_v":rail,"mask":mask,"gain_fraction":fractions,"source":source,
                         "original_identity":identity,"active_rows":sum(x["active"] for x in rows),
                         "idle_rows":sum(not x["active"] for x in rows)})
    return {"scope":"exact_frozen_fixed_signal_sources_from_cp243_not_new_execution","receipt_sha256":RECEIPTS,
            "mapping":"minimax_20k_8x","base_rate":BASE,"factor":FACTOR,"latency_samples":64,"harness":host,
            "profiles":profiles,"whole_circuit_DSP_qualified":False,"actual_reference_qualified":False,
            "original_vendor_model_qualified":False,"physical_fidelity":"not_run"}

def encoded(frozen=None):
    return (json.dumps(build(frozen),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true");args=p.parse_args()
    data=encoded(json.loads(OUT.read_bytes()) if args.check else None)
    if args.check:
        if data!=OUT.read_bytes():raise SystemExit("Frozen source assets differ from exact receipts.")
    else:OUT.write_bytes(data)
    print("48 exact fixed sources and causal harness verified; no new runtime claim.")
