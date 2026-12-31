"""Independent loaded output-impedance AC diagnostic for the translated Adder.

Inject current only into the bench output port with all external AC sources
zero. Use the baseline loaded impedance to predict separate unseen loads
without fitting to them. This is a frequency-point diagnostic, not a DSP
output-impedance model or a physical measurement.
"""
import argparse
import json
import math
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_adder_signal_reference import checked_source,model_bytes,TL072_SHA,TL074_SHA,deck,PROBES,LOADS
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_len_adder_fit import evaluate,LIMITS
from scripts.spice_decks import ac_responses

FREQS=(125,500,1000,5000,10000,20000,40000)
HOLDOUT_LOADS=((22000,22000),(220000,220000),(33000,68000))
FIT=ROOT/"database/source-revision-audits/len-adder-fit-204.json"


def injection(m74,m72,rail,side,sign=1):
    if type(side) is not int or side not in (1,2) or type(sign) is not int or sign not in (-1,1):
        raise ValueError("Require explicit output port and signed injection.")
    base=deck(m74,m72,(True,)*6,0,rail)
    if not base.endswith(".end\n"):raise ValueError("Incomplete reference deck.")
    p,n=("0",f"out{side}") if sign==1 else (f"out{side}","0")
    return base[:-5]+f"IINJECT {p} {n} AC 1\n.end\n"


def correction(loaded_impedance,baseline_ohm,load_ohm):
    for r in (baseline_ohm,load_ohm):
        if type(r) not in (int,float) or not math.isfinite(r) or r<=0:
            raise ValueError("Require explicit positive external load.")
    z=np.asarray(loaded_impedance,dtype=complex)
    denom=1+z*(1/load_ohm-1/baseline_ohm)
    if not np.isfinite(z).all() or np.any(abs(denom)<1e-12):
        raise ValueError("Nonfinite or singular output load correction.")
    return 1/denom


def measure(m74,m72):
    fits={(r["rail_v"],r["driver"]):r["fit"] for r in json.loads(FIT.read_text())["results"]
          if r["denominator_order"]==3 and r["holdout_pass"]}
    injections={f"{rail}-{side}-{sign}":injection(m74,m72,rail,side,sign)
                for rail in (12,15) for side in (1,2) for sign in (1,-1)}
    zobs=ac_responses(injections,FREQS,probes=PROBES)
    imp=[];zs={}
    for rail in (12,15):
        for side in (1,2):
            p=np.asarray(zobs[f"{rail}-{side}-1"]);n=np.asarray(zobs[f"{rail}-{side}--1"])
            z=p[:,side-1]
            sign_error=float(np.max(abs(p+n)))
            cross=float(max(np.max(abs(p[:,2-side])),np.max(abs(n[:,2-side]))))
            if sign_error>1e-10 or cross>1e-12:
                raise ValueError("Output injection sign or cross-port control failed.")
            imp.append({"rail_v":rail,"output":side,"loaded_ohm":LOADS[side-1],
                        "impedance_ohm":[[float(v.real),float(v.imag)] for v in z],
                        "sign_control_max_v":sign_error,"cross_port_max_v":cross})
            zs[(rail,side)]=z
    variants={f"{idx}-{rail}-{driver}":deck(m74,m72,(True,)*6,driver,rail,loads=loads)
              for idx,loads in enumerate(HOLDOUT_LOADS) for rail in (12,15) for driver in range(1,7)}
    actual=ac_responses(variants,FREQS,probes=PROBES)
    rows=[]
    for idx,loads in enumerate(HOLDOUT_LOADS):
        for rail in (12,15):
            for driver in range(1,7):
                side=(driver-1)//3+1
                y=np.asarray(actual[f"{idx}-{rail}-{driver}"])
                frozen=evaluate(fits[(rail,driver)],FREQS)
                idle=float(np.max(abs(y[:,2-side])))
                row={"loads_ohm":loads,"rail_v":rail,"driver":driver,"output":side,"max_idle_v":idle}
                for key,pred in (("frozen",frozen),("corrected",frozen*correction(zs[rail,side],LOADS[side-1],loads[side-1]))):
                    ratio=pred/y[:,side-1]
                    g=float(np.max(abs(20*np.log10(abs(ratio)))));p=float(np.max(abs(np.angle(ratio,deg=True))))
                    row[key]={"max_gain_error_db":g,"max_phase_error_deg":p,
                              "pass":g<=LIMITS[0] and p<=LIMITS[1] and idle<=1e-12}
                rows.append(row)
    return {"scope":"measured_loaded_output_impedance_frequency_point_diagnostic_only",
            "source_ohm":1000,"baseline_loads_ohm":LOADS,"heldout_loads_ohm":HOLDOUT_LOADS,
            "frequency_hz":FREQS,"limits_db_deg":LIMITS,"injection_current_ac_a":1,
            "injection_AC_output_observations":len(injections)*len(FREQS)*2,
            "holdout_AC_output_observations":len(rows)*len(FREQS)*2,"basis_cases":len(rows),
            "impedance":imp,"results":rows,"whole_circuit_DSP_qualified":False,
            "original_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True)
    a=p.parse_args();checked_source(a.directory)
    m74=translate_linear_poly(model_bytes(a.tl074,TL074_SHA));m72=translate_linear_poly(model_bytes(a.tl072,TL072_SHA))
    print(json.dumps(measure(m74,m72),indent=2,allow_nan=False))
