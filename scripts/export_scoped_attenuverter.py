"""Opt-in exact fixed two-input/two-output Attenuverter signal host exporter."""
import argparse
from hashlib import sha256
import itertools
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_scoped_attenuverter_portability import source_bank,qualify,profile_key,BASE,FACTOR,SOURCE_SHA,WITNESS_SHA
from scripts.build_scoped_attenuverter_sources import CASES,LIMITS,IDLE_LIMIT
from scripts.check_native_polyphase_host import native_executable
from scripts.check_scoped_attenuverter_simultaneous import TONES

SIM_SHA="7bbfb2c282ba9cf812b7d507a71e06f4666aec4a020c7cab4ccddc83dba37725"
SIM=ROOT/"database/source-revision-audits/len-attenuverter-scoped-simultaneous-316.json"
ASSETS=("Circuit.vult","circuit.cpp","circuit.h","circuit.tables.h","host.cpp","host","vultin.h","README.md")

def digest(data):return sha256(data).hexdigest()

def select(rail,mask,fractions):
    mask=tuple(mask);fractions=tuple(fractions);key=(rail,mask,fractions)
    if type(rail) is not int or any(type(v) is not bool for v in mask) or any(type(v) is not float for v in fractions) or key not in CASES:
        raise ValueError("Require exact qualified rail, fixed three jack states and gain resistance fractions.")
    bank=source_bank();matches=[v for v in bank["profiles"] if profile_key(v)==key]
    if len(matches)!=1:raise ValueError("Exact source profile missing.")
    profile=matches[0]
    data=SIM.read_bytes()
    if digest(data)!=SIM_SHA:raise ValueError("Exact simultaneous receipt differs.")
    receipt=json.loads(data)
    if receipt["whole_circuit_DSP_qualified"] is not False or receipt["actual_reference_qualified"] is not False:
        raise ValueError("Unexpected simultaneous qualification scope.")
    host=[v for v in receipt["hosts"] if profile_key(v)==key]
    if len(host)!=1 or host[0]["identity"]!=profile["original_identity"]:raise ValueError("Exact host identity differs.")
    rows=[v for v in receipt["observations"] if profile_key(v)==key]
    expected={(d,j,f) for d,j in itertools.product((1,2),repeat=2) for f in TONES[d-1]}
    if len(rows)!=8 or {(v["driver"],v["output"],v["hz"]) for v in rows}!=expected:
        raise ValueError("Missing exact simultaneous two-input witness.")
    if any(v["pass"] is not True or (v["active"] and (v["db"]>LIMITS[0] or v["deg"]>LIMITS[1])) or
           (not v["active"] and v["idle_v_per_unit"]>IDLE_LIMIT) for v in rows):raise ValueError("Simultaneous signal gate failed.")
    return profile,bank["harness"],rows

def export(rail,mask,fractions,destination):
    destination=Path(destination).absolute()
    if destination.exists() or destination.is_symlink():raise ValueError("Use a new destination.")
    profile,host,rows=select(rail,mask,fractions)
    destination.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix=".scoped-attenuverter-",dir=destination.parent) as tmp:
        stage=Path(tmp)/"bundle";stage.mkdir()
        with native_executable(profile["source"],BASE*FACTOR,harness=host) as (exe,actual):
            qualification=qualify(exe,actual,profile)
            for name in ASSETS[:-2]:shutil.copy2(exe.parent/name,stage/name)
        shutil.copy2(ROOT/"plugins/vultin.h",stage/"vultin.h")
        (stage/"README.md").write_text(
            "# Scoped fixed dual Attenuverter signal reference\n\n"
            "Two external AC-deviation input voltages and two output observations. Fixed J1/J3 input and J2 output jack normals, fixed gain-pot resistance fractions, ideal reference and zero-ohm patched input source and 100 kΩ external load where present. When J2 is not patched, output 1 is the original normalled node observed inside the fixed topology, not an independently externally loaded port. "
            "The output is an AC-deviation signal approximation; missing DC offset is not zero-voltage certification. "
            "No dynamic gain, contacts, actual LM4040 reference, LED, physical or complete circuit qualification. Diagnostic ±15 V is not the original ±12 V supply.\n\n"
            "Feed the trusted native host two whitespace-separated input columns per frame; stdout is two voltage-deviation columns at 48 kHz with 64 samples latency. "
            "Keep inputs within the separately bounded small-signal data range. No scalar fallback, VST/CLAP, real-time or arbitrary waveform claim. --wire is a diagnostic only.\n\n"
            "Source attribution: Len Popp Synth, CC BY 4.0, exact Attenuverter source revision df2c9bce0b41f2facde5b948054e239a5dcf9d07. No original CAD artwork or vendor model redistributed.\n")
        manifest={"schema_version":1,"profile":"len-popp-dual-attenuverter-scoped-causal-reference","status":"scoped_reference",
                  "rail_v":rail,"jack_mask_J1_J3_J2":list(mask),"gain_resistance_fractions":list(fractions),
                  "patched_input_source_ohm":0,"external_output_load_ohm":[100000 if mask[2] else None,100000],"inputs":2,"outputs":2,"base_rate_hz":BASE,"internal_rate_hz":BASE*FACTOR,
                  "latency_samples":64,"mapping":"minimax_20k_8x","AC_deviation_only":True,"DC_offset_qualified":False,
                  "source_revision":"df2c9bce0b41f2facde5b948054e239a5dcf9d07","source_case":"len-popp-dual-attenuverter",
                  "receipt_sha256":{"sources":SOURCE_SHA,"portability":WITNESS_SHA,"simultaneous":SIM_SHA},
                  "original_host_identity":profile["original_identity"],"host_identity":actual,"compiler_qualification":qualification,
                  "simultaneous_rows":len(rows),"active_rows":sum(v["active"] for v in rows),"idle_rows":sum(not v["active"] for v in rows),
                  "whole_circuit_DSP_qualified":False,"actual_reference_qualified":False,"original_vendor_model_qualified":False,
                  "source_completeness":"partial","plugin_qualified":False,"physical_fidelity":"not_run",
                  "files":{name:digest((stage/name).read_bytes()) for name in ASSETS}}
        (stage/"manifest.json").write_text(json.dumps(manifest,indent=2,allow_nan=False)+"\n")
        if destination.exists() or destination.is_symlink():raise ValueError("Destination appeared.")
        stage.rename(destination)
    return manifest

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--rail",type=int,required=True)
    p.add_argument("--jacks",nargs=3,type=int,choices=(0,1),metavar=("J1","J3","J2"),required=True)
    p.add_argument("--gain-fractions",nargs=2,type=float,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    print(json.dumps(export(a.rail,tuple(bool(v) for v in a.jacks),tuple(a.gain_fractions),a.out),indent=2,allow_nan=False))
