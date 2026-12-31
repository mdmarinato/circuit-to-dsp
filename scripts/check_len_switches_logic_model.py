"""Attempt the exact TI behavioral model without substitution or translation."""
import argparse,json,subprocess,zipfile
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_switches_topology import measure as topology
ZIP_SHA="b2bda1e76811512fe2b71da4f56501b55354d3dcf5e58fe3a97508135803fc02"
MODEL_SHA="302980315bc7b7530ba1f3ae3592f2ceb7a2d52c35791770e0ca9c1f6f27cad1"
URL="https://www.ti.com/lit/zip/SCEM774"
def model_bytes(path):
    if path.is_symlink() or sha256(path.read_bytes()).hexdigest()!=ZIP_SHA:raise ValueError("Exact manufacturer archive differs.")
    with zipfile.ZipFile(path) as z:
        raw=z.read("SN74HCS74.CIR")
    if sha256(raw).hexdigest()!=MODEL_SHA:raise ValueError("Exact behavioral model member differs.")
    text=raw.decode("ascii")
    if text.splitlines()[0].split()!=[".SUBCKT","SN74HCS74","Data","CLK","CLR","PRE","Q","Q_N","VCC","GND"]:
        raise ValueError("Exact behavioral model pins differ.")
    return text
def measure(directory,archive):
    topo=topology(directory)
    model=model_bytes(archive)
    # Isolated one-unit D tied to /Q, 5 V, explicit preset pulse and
    # independent clock stimulus. Not a complete button/LED/load bench.
    n=np.arange(64);x=np.where(((n//8)%2)==1,5.,0.);rate=1e6
    rows=["Exact original TI behavioral model attempt","VCC supply 0 5","VCLR clear 0 5",
          "VPRE preset 0 PWL(0 0 2u 0 3u 5 63u 5)","VIN in 0 DC 0 PWL("]
    rows += [f"+ {i/rate:.17g} {v:.17g}" for i,v in enumerate(x)]
    rows += ["+ )","XLOGIC qn in clear preset q qn supply 0 SN74HCS74",model.strip(),".end"]
    request={"deck":"\n".join(rows)+"\n","stimulus":x.tolist(),"sample_rate":rate,"probes":["q","qn"],"sweep":False}
    try:
        p=subprocess.run([sys.executable,"-m","scripts.spice_transient_worker"],input=json.dumps(request),
                         text=True,capture_output=True,cwd=ROOT,timeout=60)
        status="executed_not_independently_qualified" if p.returncode==0 else "original_execution_refused"
        # Keep the original failure category, not the copyrighted model lines.
        last=p.stderr.splitlines()[-1] if p.stderr.strip() else ""
        diagnostic=("requested transient output absent" if last.startswith("FileNotFoundError:") and last.endswith("/audio.txt not found.")
                    else "isolated worker returned failure without complete trace")
        failure=None if p.returncode==0 else {"returncode":p.returncode,"diagnostic":diagnostic}
        output=json.loads(p.stdout)["audio"] if p.returncode==0 else None
    except subprocess.TimeoutExpired:
        status="original_execution_timeout";failure={"diagnostic":"Isolated original attempt exceeded 60 seconds."};output=None
    return {"scope":"exact_manufacturer_behavioral_model_original_execution_attempt_only","manufacturer_url":URL,
            "archive_sha256":ZIP_SHA,"model_sha256":MODEL_SHA,"model_pin_order":["Data","CLK","CLR","PRE","Q","Q_N","VCC","GND"],
            "source_logic_units":[v["logic_unit"] for v in topo["channels"]],"status":status,"failure":failure,
            "observed_trace":output,"translated_or_substituted":False,"actual_logic_timing_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--archive",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.archive),indent=2,allow_nan=False))
