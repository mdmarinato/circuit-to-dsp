"""Deterministic source-only archive for the 48 observed fixed signal references."""
import argparse
from hashlib import sha256
import io
import itertools
import json
import math
from pathlib import Path
import sys
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.export_scoped_attenuverter import select,BASE,FACTOR,SIM_SHA
from scripts.check_scoped_attenuverter_portability import source_bank,witness_bank,profile_key,SOURCE_SHA,WITNESS_SHA
from scripts.build_scoped_attenuverter_sources import CASES,LIMITS,IDLE_LIMIT
from scripts.check_scoped_attenuverter_runner import TONES

RUNNER_SHA="fe3151d2ea3903711e374569e46f818e8f56880ff555ee2577096d3d6efd5752"
RUNNER=ROOT/"database/source-revision-audits/len-attenuverter-scoped-runner-319.json"

def profile_id(key):
    rail,mask,frac=key
    if type(rail) is not int or any(type(v) is not bool for v in mask) or any(type(v) is not float for v in frac) or key not in CASES:
        raise ValueError("Unknown exact fixed profile.")
    return "attenuverter-"+str(rail)+"-"+"".join(str(int(v)) for v in mask)+"-"+"-".join(str(int(v*10)) for v in frac)

def digest(data):return sha256(data).hexdigest()

def evidence(key,identity,receipt):
    if receipt["whole_circuit_DSP_qualified"] is not False or receipt["actual_reference_qualified"] is not False or receipt["physical_fidelity"]!="not_run":
        raise ValueError("Unexpected runner scope.")
    matches=[v for v in receipt["hosts"] if profile_key(v)==key]
    rows=[v for v in receipt["observations"] if profile_key(v)==key]
    expected={(d,j,f) for d,j in itertools.product((1,2),repeat=2) for f in TONES[d-1]}
    if len(matches)!=1 or matches[0]["host_identity"]!=identity or matches[0]["latency_samples"]!=64 or len(rows)!=8 or {(v["driver"],v["output"],v["hz"]) for v in rows}!=expected:
        raise ValueError("Incomplete runner identity.")
    active=[v for v in rows if v["active"]];idle=[v for v in rows if not v["active"]]
    for v in rows:
        if v["pass"] is not True:raise ValueError("Failed runner observation.")
        values=((v["db"],LIMITS[0]),(v["deg"],LIMITS[1])) if v["active"] else ((v["idle_v_per_unit"],IDLE_LIMIT),)
        if any(not math.isfinite(x) or not 0<=x<=limit for x,limit in values):raise ValueError("Runner gate differs.")
    # No active observation means no gain/phase measurement rather than an invented zero error.
    return {"active_passed":len(active),"active_total":len(active),"idle_passed":len(idle),"idle_total":len(idle),
            "max_gain_error_db":max((v["db"] for v in active),default=None),"max_phase_error_deg":max((v["deg"] for v in active),default=None),
            "max_idle_v_per_unit":max((v["idle_v_per_unit"] for v in idle),default=None),"receipt_sha256":RUNNER_SHA}

def inventory():
    raw=RUNNER.read_bytes()
    if digest(raw)!=RUNNER_SHA:raise ValueError("Exact CSV runner receipt differs.")
    receipt=json.loads(raw);bank=source_bank();witnesses=witness_bank()
    profiles=[];src={}
    for key in CASES:
        rail,mask,frac=key;v,host,_=select(*key);ident=v["original_identity"]
        if host!=bank["harness"]:raise ValueError("Source host differs.")
        w=witnesses[key]
        if w["original_identity"]!=ident:raise ValueError("Portability identity differs.")
        identifier=profile_id(key);path=f"profiles/{identifier}/Circuit.vult";src[path]=v["source"].encode()
        profiles.append({"id":identifier,"rail_v":rail,"jack_mask_J1_J3_J2":list(mask),"gain_resistance_fractions":list(frac),
                         "external_output_load_ohm":[100000 if mask[2] else None,100000],"inputs":2,"outputs":2,
                         "base_rate_hz":BASE,"internal_rate_hz":BASE*FACTOR,"latency_samples":64,"mapping":"minimax_20k_8x",
                         "source_completeness":"partial","AC_deviation_only":True,"DC_offset_qualified":False,
                         "whole_circuit_DSP_qualified":False,"actual_reference_qualified":False,"plugin_qualified":False,
                         "physical_fidelity":"not_run","sustained_evidence":evidence(key,ident,receipt),
                         "source_path":path,"original_host_identity":ident,"trace_witness":w["trace_witness"]})
    return profiles,src,bank["harness"]

def profiles():
    p,_,_=inventory()
    return [{k:v for k,v in x.items() if k not in ("original_host_identity","trace_witness","source_path")} for x in p]

def archive():
    p,assets,host=inventory()
    assets.update({"host.cpp":host.encode(),"vultin.h":(ROOT/"plugins/vultin.h").read_bytes(),
                   "README.md":(
        "# Len Popp Dual Attenuverter — scoped signal reference sources\n\n"
        "48 exact fixed rail, J1/J3/J2 normal and gain resistance-fraction choices, not 48 distinct circuits. "
        "Two AC-deviation inputs and output observations; J2 unpatched output-1 is the normalled node, not independent external load. "
        "No DC offset, original LM4040 reference, dynamic contact/pot, PCB, plugin, actual hardware or complete circuit qualification. "
        "The all-unpatched input choices are idle-only diagnostics, not measured active gain. "
        "Use repository export_scoped_attenuverter.py and run_scoped_attenuverter.py to compile and enforce exact trace witness; manual compile is not qualification. "
        "Original source: Len Popp Synth, CC BY 4.0, revision df2c9bce0b41f2facde5b948054e239a5dcf9d07. No original CAD or vendor model redistributed.\n").encode()})
    manifest={"schema_version":1,"source_case":"len-popp-dual-attenuverter","source_revision":"df2c9bce0b41f2facde5b948054e239a5dcf9d07",
              "archive_contains_executable":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run",
              "receipt_sha256":{"sources":SOURCE_SHA,"portability":WITNESS_SHA,"simultaneous":SIM_SHA,"runner":RUNNER_SHA},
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
    print(json.dumps({"profiles":48,"sha256":digest(data),"bytes":len(data),"contains_executable":False}))
