"""Opt-in two-input/six-observation Bus Driver translated signal host export."""
import argparse
from hashlib import sha256
import itertools
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_scoped_bus_driver_portability import source_bank,qualify,key,BASE,FACTOR,SOURCE_SHA,WITNESS_SHA
from scripts.build_scoped_bus_driver_sources import CASES,LIMITS,IDLE_LIMIT,OUT_PROBES,bound
from scripts.check_scoped_bus_driver_simultaneous import TONES
from scripts.check_native_polyphase_host import native_executable
from scripts.check_len_bus_driver_ideal import LOADS

SIM_SHA="e315f66090e953c7a9d11359c706c94bec0830450f752c726a38e2164587e64c"
SIM=ROOT/"database/source-revision-audits/len-bus-driver-scoped-simultaneous-332.json"
ASSETS=("Circuit.vult","circuit.cpp","circuit.h","circuit.tables.h","host.cpp","host","vultin.h","README.md")

def digest(data):return sha256(data).hexdigest()

def select(rail,mask,closed,rs):
    mask=tuple(mask);config=(rail,mask,closed,rs)
    if type(rail) is not int or any(type(v) is not bool for v in mask) or type(closed) is not bool or type(rs) is not int or config not in CASES:
        raise ValueError("Require exact rail, two fixed input contacts, switch state and source impedance.")
    bank=source_bank();profiles=[v for v in bank["profiles"] if key(v)==config]
    if len(profiles)!=1:raise ValueError("Exact source profile missing.")
    profile=profiles[0];data=SIM.read_bytes()
    if digest(data)!=SIM_SHA:raise ValueError("Exact simultaneous receipt differs.")
    receipt=json.loads(data)
    if any(receipt[name] is not False for name in ("whole_circuit_DSP_qualified","actual_power_qualified","actual_vendor_model_qualified","bus_interaction_qualified")) or receipt["physical_fidelity"]!="not_run":
        raise ValueError("Unexpected qualification scope.")
    hosts=[v for v in receipt["hosts"] if key(v)==config]
    if len(hosts)!=1 or hosts[0]["host_identity"]!=profile["original_identity"]:raise ValueError("Exact host identity differs.")
    rows=[v for v in receipt["observations"] if key(v)==config]
    expected={(d,p,f) for d in (0,1) for p in OUT_PROBES for f in TONES[d]}
    if len(rows)!=24 or {(v["driver"],v["port"],v["hz"]) for v in rows}!=expected:raise ValueError("Incomplete six-observation signal witness.")
    if any(v["pass"] is not True or (v["active"] and (not bound(v["db"],LIMITS[0]) or not bound(v["deg"],LIMITS[1]))) or
           (not v["active"] and not bound(v["idle_v"],IDLE_LIMIT)) for v in rows):raise ValueError("Signal gate failed.")
    return profile,bank["harness"],rows

def metadata(rail,mask,closed,rs):
    return {"rail_v":rail,"jack_patched_CV_gate":list(mask),"switch_closed":closed,"patched_input_source_ohm":rs,
            "bench_load_ohm":dict(zip(("cvfront","buscv","gatefront","busgate"),LOADS)),
            "inputs":2,"input_names":["cv","gate"],"output_observations":list(OUT_PROBES),
            "base_rate_hz":BASE,"internal_rate_hz":BASE*FACTOR,"latency_samples":64,
            "AC_deviation_only":True,"gate_threshold_qualified":False,
            "whole_circuit_DSP_qualified":False,"actual_power_qualified":False,"actual_vendor_model_qualified":False,
            "bus_interaction_qualified":False,"plugin_qualified":False,"physical_fidelity":"not_run",
            "source_completeness":"partial","source_case":"len-popp-bus-driver","source_revision":"df2c9bce0b41f2facde5b948054e239a5dcf9d07"}

def export(rail,mask,closed,rs,destination):
    destination=Path(destination).absolute()
    if destination.exists() or destination.is_symlink():raise ValueError("Use a new destination.")
    profile,host,rows=select(rail,mask,closed,rs)
    destination.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix=".scoped-bus-driver-",dir=destination.parent) as tmp:
        stage=Path(tmp)/"bundle";stage.mkdir()
        with native_executable(profile["source"],BASE*FACTOR,harness=host) as (exe,actual):
            qualification=qualify(exe,actual,profile)
            for name in ASSETS[:-2]:shutil.copy2(exe.parent/name,stage/name)
        shutil.copy2(ROOT/"plugins/vultin.h",stage/"vultin.h")
        (stage/"README.md").write_text(
            "# Scoped fixed Bus Driver translated signal reference\n\n"
            "Two AC-deviation voltage inputs CV/gate and six observations in this exact order: cvfront, cvbusbuffer, gatefront, gatebusbuffer, buscv, busgate. "
            "The two bus-buffer observations are distinct from the external terminals. A closed switch aliases each corresponding buffer to its terminal in this bounded model; open terminal loaded-zero is not a real drive or impedance claim. "
            "Source, fixed contact and switch state and four bench loads are in manifest; ±15 V is diagnostic, not nominal ±12 V. No digital gate threshold, dynamic switch, physical connection of two drivers, actual power qualification or full device claim. "
            "Power macro quiescent current control exceeded manufacturer screen; that refusal remains.\n\n"
            "Feed the trusted host two whitespace-separated AC-deviation voltages per frame, stdout six columns at 48 kHz, 64 samples latency. --wire is a diagnostic comparator, not circuit output. "
            "No scalar fallback, VST/CLAP, real-time or arbitrary waveform claim.\n\n"
            "Source attribution: Len Popp Synth, CC BY 4.0, exact revision df2c9bce0b41f2facde5b948054e239a5dcf9d07. No original CAD or vendor model redistributed.\n")
        manifest={"schema_version":1,"profile":"len-popp-bus-driver-scoped-causal-reference","status":"scoped_reference",**metadata(rail,mask,closed,rs),
                  "receipt_sha256":{"sources":SOURCE_SHA,"portability":WITNESS_SHA,"simultaneous":SIM_SHA},
                  "original_host_identity":profile["original_identity"],"host_identity":actual,"compiler_qualification":qualification,
                  "simultaneous_rows":len(rows),"active_rows":sum(v["active"] for v in rows),"idle_rows":sum(not v["active"] for v in rows),
                  "files":{name:digest((stage/name).read_bytes()) for name in ASSETS}}
        (stage/"manifest.json").write_text(json.dumps(manifest,indent=2,allow_nan=False)+"\n")
        if destination.exists() or destination.is_symlink():raise ValueError("Destination appeared.")
        stage.rename(destination)
    return manifest

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--rail",type=int,required=True)
    p.add_argument("--jacks",nargs=2,type=int,choices=(0,1),metavar=("CV","GATE"),required=True)
    p.add_argument("--switch",type=int,choices=(0,1),required=True);p.add_argument("--source-ohm",type=int,required=True)
    p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    print(json.dumps(export(a.rail,tuple(bool(v) for v in a.jacks),bool(a.switch),a.source_ohm,a.out),indent=2,allow_nan=False))
