"""Deterministic source-only archive of the exact fixed Bus Driver signal references."""
import argparse
from hashlib import sha256
import io
import itertools
import json
from pathlib import Path
import sys
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.export_scoped_bus_driver import select,metadata,SIM_SHA
from scripts.check_scoped_bus_driver_portability import source_bank,witness_bank,key,SOURCE_SHA,WITNESS_SHA
from scripts.build_scoped_bus_driver_sources import CASES,LIMITS,IDLE_LIMIT,OUT_PROBES,bound
from scripts.check_scoped_bus_driver_runner import TONES

RUNNER_SHA="09bba398d55e7e564e3ab5ef79348165acadbbadf224062d7f9b06061b7bc355"
RUNNER=ROOT/"database/source-revision-audits/len-bus-driver-scoped-runner-335.json"
def digest(data):return sha256(data).hexdigest()
def profile_id(config):
    rail,mask,closed,rs=config
    if type(rail) is not int or any(type(v) is not bool for v in mask) or type(closed) is not bool or type(rs) is not int or config not in CASES:
        raise ValueError("Unknown exact fixed signal profile.")
    return "bus-driver-"+str(rail)+"-"+"".join(str(int(v)) for v in mask)+"-"+str(int(closed))+"-"+str(rs)
def evidence(config,identity,receipt):
    if any(receipt[name] is not False for name in ("whole_circuit_DSP_qualified","actual_power_qualified","actual_vendor_model_qualified","bus_interaction_qualified")) or receipt["physical_fidelity"]!="not_run":
        raise ValueError("Unexpected runner scope.")
    hosts=[v for v in receipt["hosts"] if key(v)==config];rows=[v for v in receipt["observations"] if key(v)==config]
    expected={(d,p,f) for d in (0,1) for p in OUT_PROBES for f in TONES[d]}
    if len(hosts)!=1 or hosts[0]["host_identity"]!=identity or hosts[0]["latency_samples"]!=64 or len(rows)!=24 or {(v["driver"],v["port"],v["hz"]) for v in rows}!=expected:
        raise ValueError("Incomplete file runner identity.")
    active=[v for v in rows if v["active"]];idle=[v for v in rows if not v["active"]]
    for v in rows:
        if v["pass"] is not True:raise ValueError("Failed runner observation.")
        values=((v["db"],LIMITS[0]),(v["deg"],LIMITS[1])) if v["active"] else ((v["idle_v"],IDLE_LIMIT),)
        if any(not bound(x,l) for x,l in values):raise ValueError("Runner gate differs.")
    return {"active_passed":len(active),"active_total":len(active),"idle_passed":len(idle),"idle_total":len(idle),
            "max_gain_error_db":max((v["db"] for v in active),default=None),"max_phase_error_deg":max((v["deg"] for v in active),default=None),
            "max_idle_v_per_unit":max((v["idle_v"] for v in idle),default=None),"receipt_sha256":RUNNER_SHA}

def inventory():
    raw=RUNNER.read_bytes()
    if digest(raw)!=RUNNER_SHA:raise ValueError("Exact file runner receipt differs.")
    receipt=json.loads(raw);bank=source_bank();w=witness_bank();result=[];src={}
    for config in CASES:
        v,h,_=select(*config);ident=v["original_identity"];witness=w[config]
        if h!=bank["harness"] or witness["original_identity"]!=ident:raise ValueError("Exact source/host identity differs.")
        identifier=profile_id(config);path=f"profiles/{identifier}/Circuit.vult";src[path]=v["source"].encode()
        result.append({"id":identifier,**metadata(*config),"sustained_evidence":evidence(config,ident,receipt),"source_path":path,
                       "original_host_identity":ident,"trace_witness":witness["trace_witness"]})
    return result,src,bank["harness"]

def profiles():
    result,_,_=inventory();return [{k:v for k,v in x.items() if k not in ("original_host_identity","trace_witness","source_path")} for x in result]

def archive():
    p,assets,h=inventory()
    assets.update({"host.cpp":h.encode(),"vultin.h":(ROOT/"plugins/vultin.h").read_bytes(),
        "README.md":("# Len Popp Bus Driver — fixed AC-deviation signal sources\n\n"
          "32 fixed conditions of one circuit, two inputs and six observations (cvfront, cvbusbuffer, gatefront, gatebusbuffer, buscv, busgate). "
          "Open loaded-zero and closed alias are bounded numerical terminal relations, not independent physical drivers, physical impedance or actual bus interaction. "
          "Original translated model failed the quiescent current screen; no power, gate threshold, dynamic switching or whole circuit qualification. "
          "Idle-only conditions have no measured active gain/phase. "
          "Use repository export_scoped_bus_driver.py and run_scoped_bus_driver.py to compile and enforce exact actual trace witness. No executable or vendor model included. "
          "Original source Len Popp Synth, CC BY 4.0, revision df2c9bce0b41f2facde5b948054e239a5dcf9d07.\n").encode()})
    manifest={"schema_version":1,"source_case":"len-popp-bus-driver","archive_contains_executable":False,
        "whole_circuit_DSP_qualified":False,"actual_power_qualified":False,"bus_interaction_qualified":False,
        "physical_fidelity":"not_run","receipt_sha256":{"sources":SOURCE_SHA,"portability":WITNESS_SHA,"simultaneous":SIM_SHA,"runner":RUNNER_SHA},
        "profiles":p,"files":{k:digest(v) for k,v in assets.items()}}
    assets["manifest.json"]=(json.dumps(manifest,indent=2,allow_nan=False)+"\n").encode()
    output=io.BytesIO()
    with ZipFile(output,"w",compression=ZIP_DEFLATED,compresslevel=9) as z:
        for k in sorted(assets):
            info=ZipInfo(k,date_time=(1980,1,1,0,0,0));info.compress_type=ZIP_DEFLATED;info.external_attr=0o100644<<16
            z.writestr(info,assets[k])
    return output.getvalue()
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    data=archive()
    with a.out.open("xb") as f:f.write(data)
    print(json.dumps({"profiles":32,"sha256":digest(data),"bytes":len(data),"contains_executable":False}))
