"""Bind the browser-compatible fixed bank to actual CP325 per-choice evidence."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_scoped_attenuverter_portability import source_bank,profile_key
from scripts.export_scoped_attenuverter_source import profile_id
from scripts.check_scoped_attenuverter_js_runtime import TONES,LIMITS,IDLE_LIMIT

SHA="b9bfcb59ea5da13a0a4bc038eb0deaca8aecfdd92660a2e226186995aaf9f601"
TARGET=ROOT/"web/scoped-attenuverter-runtime-evidence.js"

def build():
    raw=(ROOT/"database/source-revision-audits/len-attenuverter-scoped-js-runtime-325.json").read_bytes()
    if sha256(raw).hexdigest()!=SHA:raise ValueError("Exact runtime receipt differs.")
    receipt=json.loads(raw);bank=source_bank();result={}
    hosts={profile_key(h):h for h in receipt["hosts"]}
    if len(hosts)!=48 or receipt["whole_circuit_DSP_qualified"] is not False or receipt["physical_fidelity"]!="not_run":
        raise ValueError("Unexpected runtime scope.")
    for v in bank["profiles"]:
        key=profile_key(v);h=hosts[key];rows=[r for r in receipt["observations"] if profile_key(r)==key]
        if h["source_sha256"]!=v["original_identity"]["source_sha256"] or h["repeat_exact"] is not True or h["block_exact"] is not True:
            raise ValueError("Exact runtime identity/reset differs.")
        expected={(d,j,f) for d in (1,2) for j in (1,2) for f in TONES[d-1]}
        if len(rows)!=8 or {(r["driver"],r["output"],r["hz"]) for r in rows}!=expected or any(r["pass"] is not True for r in rows):
            raise ValueError("Incomplete or failed runtime observations.")
        active=[r for r in rows if r["active"]];idle=[r for r in rows if not r["active"]]
        db=max((r["db"] for r in active),default=None);deg=max((r["deg"] for r in active),default=None);peak=max((r["idle_v_per_unit"] for r in idle),default=None)
        if any(val is not None and not 0<=val<=limit for val,limit in ((db,LIMITS[0]),(deg,LIMITS[1]),(peak,IDLE_LIMIT))):
            raise ValueError("Runtime gate differs.")
        result[profile_id(key)]={"source_sha256":h["source_sha256"],"js_sha256":h["js_sha256"],
             "active_total":len(active),"idle_total":len(idle),"max_gain_error_db":db,"max_phase_error_deg":deg,
             "max_idle_v_per_unit":peak}
    data={"scope":"actual_static_js_attenuverter_independent_translated_signal_only","receipt_sha256":SHA,
          "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run","profiles":result}
    return "// Generated exact actual static-runtime evidence; not hardware.\nglobalThis.scopedAttenuverterRuntimeEvidence="+json.dumps(data,indent=2,allow_nan=False)+";\n"

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true");a=p.parse_args();s=build()
    if a.check:
        if TARGET.read_text()!=s:raise ValueError("Stale local runtime evidence.")
    else:TARGET.write_text(s)
    print("48 exact per-choice actual runtime evidence records verified.")
