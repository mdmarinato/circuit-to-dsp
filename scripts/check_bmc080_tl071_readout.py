"""Translated TL071 family output stage experiment; keep original POLY refusal."""
import argparse
import itertools
import json
import sys
import subprocess
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc080_tl071_source import verified_model,MODEL_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_bmc080_output_stage import deck,DRIVES,SOURCES,LOADS,FREQS,reference
from scripts.check_bmc047_tl074_boundary import compare,DB_LIMIT,PHASE_LIMIT,NULL_LIMIT
from scripts.spice_decks import ac_deck

PRIOR="19c8c424e499f02d5d9a584a8fd1a1b8b5a3adb0a879928e38d99a9d6464deca"
RAILS=(12.,15.)
PROBES=("raw","out")
TIMEOUT_S=12
CANDIDATE_CASES=tuple(itertools.product(RAILS,DRIVES,SOURCES,LOADS))


def translated(model,rail,drive,sources,load):
    lines=[line for line in deck(drive,sources,load).splitlines()if line not in (".end","")and not line.startswith("Eamp")]
    lines.extend([f"Vrailp railp 0 DC {rail}",f"Vrailn railn 0 DC {-rail}","Xreadout inp inm railp railn raw TL071"])
    return "\n".join(lines+model.strip().splitlines()+[".end",""])


def measure(directory):
    if sha256((ROOT/"database/source-revision-audits/bmc080-tl071-source-765.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Original unmodified engine receipt differs")
    model=translate_linear_poly(verified_model(directory))
    rows=[]
    refused=[]
    for rail,drive,sources,load in CANDIDATE_CASES:
        key={"rail_magnitude_v":rail,"drive":drive,"source_ohms":sources,"load_ohm":load}
        # A bounded per-deck attempt retains the denominator instead of
        # abandoning the sweep on an engine timeout. No model parameters
        # or artificial DC return are changed to obtain a result.
        request={"deck":ac_deck(translated(model,rail,drive,sources,load)),
                 "frequencies":FREQS,"vectors":[f"v({p})"for p in PROBES]}
        try:
            p=subprocess.run([sys.executable,"-m","scripts.spice_ac_worker"],input=json.dumps(request),
                             text=True,capture_output=True,cwd=ROOT,check=True,timeout=TIMEOUT_S)
            data=json.loads(p.stdout)
            if len(data)!=len(FREQS) or any(len(a)!=len(PROBES)for a in data):
                raise ValueError("Incomplete output vector")
        except subprocess.TimeoutExpired:
            refused.append({**key,"status":"refused_worker_timeout","frequency_count_not_observed":len(FREQS)})
            continue
        except (subprocess.CalledProcessError,ValueError) as exc:
            refused.append({**key,"status":"refused_no_complete_vector","error_type":type(exc).__name__,
                            "frequency_count_not_observed":len(FREQS)})
            continue
        for hz,values in zip(FREQS,data):
            actual=[complex(*a)for a in values]
            want=reference(drive,sources,load,hz)[1:]
            checks=[compare(a,b)for a,b in zip(actual,want)]
            is_null=all(v==0 for v in want)
            rows.append({**key,"frequency_hz":hz,"actual":[[a.real,a.imag]for a in actual],
                         "ideal":[[w.real,w.imag]for w in want],"checks":checks,"null_case":is_null,
                         "pass":all(c["pass"]for c in checks)})
    return {"scope":"BMC080_translated_TL071_AC_readout_explicit_source_and_output_loads",
            "original_refusal_receipt_sha256":PRIOR,"model_sha256":MODEL_SHA,
            "translation":"two_exact_linear_POLY_statements_only","model_nominal_rails_v":[-15,15],
            "12v_is_extrapolation_diagnostic":True,"original_module_15v_build_untested":True,
            "limits":{"gain_db":DB_LIMIT,"phase_deg":PHASE_LIMIT,"null_VV":NULL_LIMIT},
            "worker_timeout_s":TIMEOUT_S,"attempted_decks":len(CANDIDATE_CASES),
            "refused_decks":refused,"rows":rows,"passes":sum(r["pass"]for r in rows),
            "planned_frequency_cases":len(CANDIDATE_CASES)*len(FREQS),
            "invalid_initial_wrapper_misparsed_rail_sources_as_rheostats":True,
            "invalid_attempt_not_counted_as_model_refusal":True,
            "null_cases":sum(r["null_case"]for r in rows),
            "null_passes":sum(r["null_case"]and r["pass"]for r in rows),
            "native_POLY_engine_qualified":False,"actual_ladder_loop_and_package_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
