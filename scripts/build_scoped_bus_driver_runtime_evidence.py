"""Bind the browser-compatible fixed bank to actual CP341 per-choice evidence."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_scoped_bus_driver_portability import source_bank,key
from scripts.export_scoped_bus_driver_source import profile_id
from scripts.check_scoped_bus_driver_js_runtime import TONES,LIMITS,IDLE_LIMIT,OUT_PROBES

SHA="a04bbf541aaa359676ca9c29a213ac73a229d36d87fdf22e01d6c8db2ce1bdda"
TARGET=ROOT/"web/scoped-bus-driver-runtime-evidence.js"

def build():
    raw=(ROOT/"database/source-revision-audits/len-bus-driver-scoped-js-runtime-341.json").read_bytes()
    if sha256(raw).hexdigest()!=SHA:raise ValueError("Exact runtime receipt differs.")
    receipt=json.loads(raw);bank=source_bank();result={}
    hosts={key(h):h for h in receipt["hosts"]}
    if len(hosts)!=32 or any(receipt[k] is not False for k in ("whole_circuit_DSP_qualified","actual_power_qualified","bus_interaction_qualified")) or receipt["physical_fidelity"]!="not_run":
        raise ValueError("Unexpected runtime scope.")
    for v in bank["profiles"]:
        config=key(v);h=hosts[config];rows=[r for r in receipt["observations"] if key(r)==config]
        if h["source_sha256"]!=v["original_identity"]["source_sha256"] or h["repeat_exact"] is not True or h["block_exact"] is not True or h["terminal_relation_exact"] is not True:
            raise ValueError("Exact runtime identity/reset differs.")
        expected={(d,p,f) for d in (0,1) for p in OUT_PROBES for f in TONES[d]}
        if len(rows)!=24 or {(r["driver"],r["port"],r["hz"]) for r in rows}!=expected or any(r["pass"] is not True for r in rows):
            raise ValueError("Incomplete or failed runtime observations.")
        active=[r for r in rows if r["active"]];idle=[r for r in rows if not r["active"]]
        db=max((r["db"] for r in active),default=None);deg=max((r["deg"] for r in active),default=None);peak=max((r["idle_v"] for r in idle),default=None)
        if any(val is not None and not 0<=val<=limit for val,limit in ((db,LIMITS[0]),(deg,LIMITS[1]),(peak,IDLE_LIMIT))):
            raise ValueError("Runtime gate differs.")
        result[profile_id(config)]={"source_sha256":h["source_sha256"],"js_sha256":h["js_sha256"],
             "active_total":len(active),"idle_total":len(idle),"max_gain_error_db":db,"max_phase_error_deg":deg,
             "max_idle_v_per_unit":peak}
    data={"scope":"actual_static_js_bus_driver_independent_translated_signal_only","receipt_sha256":SHA,
          "whole_circuit_DSP_qualified":False,"actual_power_qualified":False,"bus_interaction_qualified":False,"physical_fidelity":"not_run","profiles":result}
    return "// Generated exact actual static-runtime evidence; not hardware.\nglobalThis.scopedBusDriverRuntimeEvidence="+json.dumps(data,indent=2,allow_nan=False)+";\n"

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true");a=p.parse_args();s=build()
    if a.check:
        if TARGET.read_text()!=s:raise ValueError("Stale local runtime evidence.")
    else:TARGET.write_text(s)
    print("32 exact per-choice actual runtime evidence records verified.")
