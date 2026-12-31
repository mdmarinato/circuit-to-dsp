"""Deterministic source-only archive of an exact scoped Adder host.

No compiler execution or binary publication within this source download.
The packaged source witness must still be qualified on the user's compiler.
"""
import argparse
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import sys
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.export_scoped_adder import select,portability_profile,RECEIPTS,PORTABILITY_SHA,BASE,FACTOR,BOUNDARIES


def profile_id(rail,boundary):
    if type(rail) is not int or rail not in (12,15) or tuple(boundary) not in BOUNDARIES or any(type(v) is not int for v in boundary):
        raise ValueError("Require exact registered profile.")
    return "adder-"+str(rail)+"-"+"-".join(str(v) for v in boundary)


def parse_profile(identifier):
    for rail in (12,15):
        for b in BOUNDARIES:
            if profile_id(rail,b)==identifier:return rail,b
    raise ValueError("Unknown scoped Adder profile.")


SUSTAINED_SHA="af7107f41560252341705c8762791aff23fd24b3189f11532296897376eeb79c"


def sustained_evidence(rail,boundary,identity):
    data=(ROOT/"database/source-revision-audits/len-adder-scoped-runner-301.json").read_bytes()
    if sha256(data).hexdigest()!=SUSTAINED_SHA:raise ValueError("Exact sustained runner receipt differs.")
    r=json.loads(data)
    hosts=[v for v in r["hosts"] if v["rail_v"]==rail and tuple(v["boundary"])==tuple(boundary)]
    if len(hosts)!=1 or hosts[0]["host_identity"]!=identity or r["whole_circuit_DSP_qualified"] is not False:
        raise ValueError("Sustained reference scope/identity differs.")
    rows=[v for v in r["observations"] if v["rail_v"]==rail and tuple(v["boundary"])==tuple(boundary)]
    expected={(d,f,p) for d,fs in enumerate(r["tones_hz"]) for f in fs for p in ("out1","out2")}
    if len(rows)!=24 or {(v["driver"],v["hz"],v["port"]) for v in rows}!=expected or any(v["pass"] is not True for v in rows):
        raise ValueError("Incomplete or failed sustained reference observations.")
    active=[v for v in rows if v["active"]];idle=[v for v in rows if not v["active"]]
    if len(active)!=12 or len(idle)!=12 or any(v["active"]!=(int(v["port"][-1])-1==v["driver"]//3) for v in rows):
        raise ValueError("Sustained reference route roles differ.")
    db=max(v["db"] for v in active);deg=max(v["deg"] for v in active);peak=max(v["idle_v"] for v in idle)
    if any(not math.isfinite(v) or not 0<=v<=limit for v,limit in ((db,.001),(deg,.05),(peak,1e-8))):
        raise ValueError("Sustained reference exceeds recorded gates.")
    return {"scope":"actual_scoped_csv_runner_independent_synthetic_multitone_translated_signal_only",
            "active_passed":12,"active_total":12,"idle_passed":12,"idle_total":12,
            "max_gain_error_db":db,"max_phase_error_deg":deg,"max_idle_v_per_unit":peak,
            "receipt_sha256":SUSTAINED_SHA,"hardware":"not_run"}


def metadata(rail,boundary):
    source,host,identity,rows=select(rail,boundary)
    witness,_=portability_profile(rail,boundary)
    return {"id":profile_id(rail,boundary),"name":"Len Popp Precision Adder · scoped causal signal reference",
            "source_case":"len-popp-precision-adder","source_revision":"df2c9bce0b41f2facde5b948054e239a5dcf9d07",
            "source_url":"https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Adder",
            "source_license":"CC BY 4.0, Len Popp; no original native CAD or vendor model redistributed",
            "rail_v":rail,"source_load_ohm":list(boundary),"inputs":6,"outputs":2,"all_jacks_plugged":True,
            "base_rate_hz":BASE,"internal_rate_hz":BASE*FACTOR,"latency_samples":64,
            "scope":"fixed translated-model small-signal reference",
            "source_completeness":"partial","status":"scoped_reference",
            "whole_circuit_DSP_qualified":False,"plugin_qualified":False,"physical_fidelity":"not_run",
            "signal_witness_count":len(rows),"sustained_evidence":sustained_evidence(rail,boundary,identity),"original_host_identity":identity,
            "receipt_sha256":RECEIPTS,"portability_receipt_sha256":PORTABILITY_SHA,
            "exact_trace_witness":witness["exact_trace_witness"]}


def profiles():
    result=[]
    for rail in (12,15):
        for b in BOUNDARIES:
            d=metadata(rail,b)
            result.append({k:v for k,v in d.items() if k not in ("original_host_identity","exact_trace_witness","receipt_sha256")})
    return result


def archive(identifier):
    rail,b=parse_profile(identifier)
    source,host,_,_=select(rail,b)
    manifest=metadata(rail,b)
    readme=(
        "# Scoped local Adder signal reference — source only\n\n"
        "This is not a complete circuit, an executable download, or a plugin. "
        "The archive contains the pinned six-input/two-output Vult source and causal C++ harness, "
        "with original witness hashes. Fixed external source/load and ideal rail boundaries; "
        "all jacks plugged, 48 kHz external / 384 kHz internal rate, 64 samples latency. "
        "No mono fallback, physical qualification or actual vendor model claim.\n\n"
        "For an admitted executable, use the repository's scripts/export_scoped_adder.py and "
        "scripts/run_scoped_adder.py against this exact profile; they compile trusted repository code "
        "and require identical recorded basis/wire/multichannel traces before execution admission. "
        "A manually compiled copy is not automatically qualified. See docs/scoped-adder-export.md.\n"
    )
    assets={"Circuit.vult":source.encode(),"host.cpp":host.encode(),"vultin.h":(ROOT/"plugins/vultin.h").read_bytes(),
            "README.md":readme.encode()}
    manifest["archive_contains_executable"]=False
    manifest["files"]={k:sha256(v).hexdigest() for k,v in assets.items()}
    assets["manifest.json"]=(json.dumps(manifest,indent=2,allow_nan=False)+"\n").encode()
    result=io.BytesIO()
    with ZipFile(result,"w",compression=ZIP_DEFLATED,compresslevel=9) as z:
        for k in sorted(assets):
            info=ZipInfo(k,date_time=(1980,1,1,0,0,0));info.compress_type=ZIP_DEFLATED;info.external_attr=0o100644<<16
            z.writestr(info,assets[k])
    return result.getvalue()


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--profile",required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();data=archive(a.profile)
    with a.out.open("xb") as f:f.write(data)
    print(json.dumps({"profile":a.profile,"sha256":sha256(data).hexdigest(),"bytes":len(data),"contains_executable":False}))
