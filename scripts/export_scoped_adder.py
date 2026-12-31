"""Export an exact, opt-in six-input/two-output Adder signal host.

This is a tested fixed-boundary translated-model reference, not a general
schematic conversion, complete physical model, Studio default or plugin.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_adder_boundary_discrete import combined_source,BOUNDARIES
from scripts.check_len_adder_host import harness,BASE,FREQS
from scripts.check_native_polyphase_host import native_executable

RECEIPTS={
    "len-adder-fit-204.json":"365793bd5980290a4518b8ac04ef541acc2124bcd978471e433f83b4877f73f6",
    "len-adder-proper-impedance-217.json":"37f8c20f4fcc4dfa455796fdc42b6b319be31791c045e5ddf65a6a66f28b1cae",
    "len-adder-boundary-host-224.json":"327343ad5a93df0f452236132cb7c203e9a54e146b6eb550d6467463f9b41e8d",
}
PORTABILITY_SHA="699f22abd33b9b62c1645073ea83d60837605e7cdc119e0a83bd54bbf1a8c420"
FACTOR=8
LIMITS=(.001,.05)
GATES=("JS_absolute","native_absolute","JS_wire_relative","native_wire_relative")
ASSETS=("Circuit.vult","circuit.cpp","circuit.h","circuit.tables.h","host.cpp","host","vultin.h","README.md")


def digest(data):return sha256(data).hexdigest()


def verified_receipt(name,root=ROOT):
    data=(root/"database/source-revision-audits"/name).read_bytes()
    if digest(data)!=RECEIPTS[name]:raise ValueError("Exact input receipt differs: "+name)
    return json.loads(data)


def portability_profile(rail,boundary,root=ROOT):
    data=(root/"database/source-revision-audits/len-adder-scoped-portability-302.json").read_bytes()
    if digest(data)!=PORTABILITY_SHA:raise ValueError("Exact portability receipt differs.")
    r=json.loads(data)
    matches=[v for v in r["profiles"] if v["rail_v"]==rail and tuple(v["boundary"])==tuple(boundary)]
    if len(matches)!=1 or r["whole_circuit_DSP_qualified"] is not False:
        raise ValueError("Missing exact scoped portability profile.")
    return matches[0],r["harness"]


def select(rail,boundary,root=ROOT,*,recompute=False):
    if type(rail) is not int or rail not in (12,15) or tuple(boundary) not in BOUNDARIES or any(type(v) is not int for v in boundary):
        raise ValueError("Require one exact qualified rail/source/load boundary.")
    fit=verified_receipt("len-adder-fit-204.json",root)
    port=verified_receipt("len-adder-proper-impedance-217.json",root)
    receipt=verified_receipt("len-adder-boundary-host-224.json",root)
    if tuple(receipt["limits_db_deg"])!=LIMITS or tuple(receipt["frequency_hz"])!=FREQS or receipt["whole_circuit_DSP_qualified"] is not False:
        raise ValueError("Qualification scope differs.")
    hosts=[v for v in receipt["hosts"] if tuple(v["boundary"])==tuple(boundary) and v["factor"]==FACTOR and v["rail"]==rail]
    if len(hosts)!=1 or hosts[0]["extra_latency_samples"]!=64 or hosts[0]["cross_bus"]!=0 or hosts[0]["JS_partition_peak"]!=0:
        raise ValueError("Exact causal host evidence missing.")
    rows=[v for v in receipt["observations"] if tuple(v["boundary"])==tuple(boundary) and v["factor"]==FACTOR and v["rail"]==rail]
    expected={(d,(d-1)//3+1,f) for d in range(1,7) for f in FREQS}
    if len(rows)!=len(expected) or {(v["driver"],v["output"],v["hz"]) for v in rows}!=expected:
        raise ValueError("Incomplete six-input/two-output witness.")
    if any(g["pass"] is not True or len(g["error_db_deg"])!=2 or any(x<0 or x>limit for x,limit in zip(g["error_db_deg"],LIMITS))
           for v in rows for g in (v[k] for k in GATES)):
        raise ValueError("Failed scoped host witness.")
    pop=[v for v in fit["results"] if v["rail_v"]==rail and v["denominator_order"]==3]
    z=[v["fit"] for v in port["results"] if v["rail_v"]==rail and v["order"]==4 and v["qualified_for_discrete_study"]]
    identity=hosts[0]["identities"]
    if recompute:
        src=combined_source(pop,z,BASE*FACTOR,tuple(boundary))
        host=harness(FACTOR)
    else:
        witness,host=portability_profile(rail,boundary,root)
        src=witness["source"]
        if witness["original_identity"]!=identity:
            raise ValueError("Portability and original compiler identity differ.")
    if digest(src.encode())!=identity["source_sha256"] or digest(host.encode())!=identity["harness_sha256"]:
        raise ValueError("Generated Vult or host differs from recorded evidence.")
    return src,host,identity,rows


def qualify_compiler(exe,actual,expected,rail,boundary):
    # Compiler's display line is not erased or conflated with the original.
    # An alternate implementation must pass the complete actual bit witness.
    if set(actual)!=set(expected) or any(actual[k]!=expected[k] for k in expected if k!="compiler"):
        raise ValueError("Generated code/harness identity differs from pinned host receipt.")
    if not isinstance(actual["compiler"],str) or not actual["compiler"]:
        raise ValueError("Missing actual compiler identity.")
    from scripts.check_scoped_adder_portability import capture
    reference,_=portability_profile(rail,boundary)
    witness=capture(exe)
    if witness!=reference["exact_trace_witness"]:
        raise ValueError("Actual compiled trace differs from pinned portability witness.")
    return {"mode":"original_compiler_exact_witness" if actual["compiler"]==expected["compiler"] else "alternate_compiler_exact_witness",
            "actual_compiler":actual["compiler"],"original_compiler":expected["compiler"],
            "witness_receipt_sha256":PORTABILITY_SHA,"exact_trace_witness":witness}


def export(rail,boundary,destination):
    destination=Path(destination).absolute()
    if destination.exists() or destination.is_symlink():raise ValueError("Use a new destination.")
    src,host,expected,rows=select(rail,boundary)
    destination.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix=".scoped-adder-",dir=destination.parent) as tmp:
        stage=Path(tmp)/"bundle";stage.mkdir()
        with native_executable(src,BASE*FACTOR,harness=host) as (exe,actual):
            qualification=qualify_compiler(exe,actual,expected,rail,boundary)
            for name in ASSETS[:-2]:
                shutil.copy2(exe.parent/name,stage/name)
        shutil.copy2(ROOT/"plugins/vultin.h",stage/"vultin.h")
        (stage/"README.md").write_text(
            "# Experimental scoped Adder signal reference\n\n"
            "Six independent input voltages per line (input 1–6; all jacks plugged), two output voltage observations. "
            "The first three inputs feed output 1, the other three output 2. Fixed 48 kHz host, 8× internal rate, 64-sample latency.\n\n"
            "Run the local compiled host with whitespace-separated six-column numeric frames on stdin; stdout has two columns. "
            "Do not use the Vult scalar process fallback as a substitute for the six-input route. "
            "The host is a translated-model small-signal diagnostic only, not a VST/CLAP plugin, real-time CPU guarantee, arbitrary-level audio qualification, original manufacturer model, or physical circuit. "
            "Original LED, shared package, supply and PCB limitations remain. Exact rail and external load/source boundary in manifest. "
            "The optional --wire mode is a diagnostic comparison, not circuit output.\n\n"
            "Source attribution: Len Popp Synth, CC BY 4.0, exact Adder source revision df2c9bce0b41f2facde5b948054e239a5dcf9d07. "
            "See original source and recorded project evidence; no original CAD artwork or vendor model redistributed.\n")
        manifest={"schema_version":1,"profile":"len-popp-precision-adder-scoped-causal-reference",
                  "status":"scoped_reference","rail_v":rail,"source_load_ohm":list(boundary),"inputs":6,"outputs":2,
                  "all_jacks_plugged":True,"base_rate_hz":BASE,"internal_rate_hz":BASE*FACTOR,"latency_samples":64,
                  "source_revision":"df2c9bce0b41f2facde5b948054e239a5dcf9d07","source_case":"len-popp-precision-adder",
                  "receipt_sha256":RECEIPTS,"host_identity":actual,"original_host_identity":expected,"compiler_qualification":qualification,"signal_witness_count":len(rows),
                  "limits_db_deg":list(LIMITS),"source_completeness":"partial","whole_circuit_DSP_qualified":False,
                  "actual_vendor_model_qualified":False,"plugin_qualified":False,"physical_fidelity":"not_run",
                  "files":{n:digest((stage/n).read_bytes()) for n in ASSETS}}
        (stage/"manifest.json").write_text(json.dumps(manifest,indent=2,allow_nan=False)+"\n")
        if destination.exists() or destination.is_symlink():raise ValueError("Destination appeared.")
        stage.rename(destination)
    return manifest


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--rail",type=int,required=True)
    p.add_argument("--boundary",nargs=3,type=int,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();print(json.dumps(export(a.rail,tuple(a.boundary),a.out),indent=2,allow_nan=False))
