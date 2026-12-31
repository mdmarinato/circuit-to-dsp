"""Independent ideal-rail perturbations of the translated signal macro scope.

Only the ten signal amplifier instances and the original ideal decoupling
capacitors. Exact independent ideal bench rails, no U3 indicators, connector,
real supply impedance, common package, ESR or physical PSRR qualification.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_adder_signal_reference import checked_source,model_bytes,TL072_SHA,TL074_SHA,deck,PROBES
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_len_adder_power_caps import CAPS,audit,LEDGER
from scripts.spice_decks import ac_responses

FREQS=(20,125,1000,5000,10000,20000,40000)
DRIVES=("supply_positive","supply_negative","signal_1","signal_4")
NODE={"+12V":"vplus","-12V":"vminus","GND":"0"}


def supply_deck(m74,m72,rail,drive,caps):
    if drive not in DRIVES or type(caps) is not bool or rail not in (12,15):
        raise ValueError("Explicit ideal supply test boundary required.")
    driver=1 if drive=="signal_1" else 4 if drive=="signal_4" else 0
    d=deck(m74,m72,(True,)*6,driver,rail)
    for name,value,active in (("VP",rail,drive=="supply_positive"),("VN",-rail,drive=="supply_negative")):
        old=f"{name} {'vplus' if name=='VP' else 'vminus'} 0 {value}\n"
        if d.count(old)!=1:raise ValueError("Original rail record differs.")
        d=d.replace(old,old.rstrip()+f" AC {int(active)}\n")
    if caps:
        d=d[:-5]+"".join(f"{ref} {NODE[a]} {NODE[b]} {v:.17e}\n" for ref,(_,a,b,v) in CAPS.items())+".end\n"
    return d


def measure(m74,m72):
    cap=audit(json.loads(LEDGER.read_text())["ledger"])
    variants={f"{rail}-{drv}-{enabled}":supply_deck(m74,m72,rail,drv,enabled) for rail in (12,15)
              for drv in DRIVES for enabled in (False,True)}
    actual=ac_responses(variants,FREQS,probes=PROBES,voltage_current_probes=("VP","VN"))
    rows=[]
    for rail in (12,15):
        for drv in DRIVES:
            a=np.asarray(actual[f"{rail}-{drv}-False"]);b=np.asarray(actual[f"{rail}-{drv}-True"])
            expected=np.zeros((len(FREQS),2),complex)
            if drv.startswith("supply_"):
                side=0 if drv=="supply_positive" else 1
                expected[:,side]=-2j*np.pi*np.asarray(FREQS)*cap[("positive" if side==0 else "negative")+"_f"]
            err=float(np.max(abs((b[:,2:]-a[:,2:])-expected)))
            rows.append({"rail_v":rail,"drive":drv,"max_output_with_without_caps_v":float(np.max(abs(a[:,:2]-b[:,:2]))),
                         "max_cap_admittance_delta_error_a":err,"max_output_v_by_port":np.max(abs(b[:,:2]),axis=0).tolist(),
                         "max_signal_macro_rail_current_a":np.max(abs(a[:,2:]),axis=0).tolist(),
                         "ideal_cap_delta_pass":err<=1e-10})
    return {"scope":"translated_signal_macros_ideal_rail_perturbation_only","frequency_hz":FREQS,"drives":DRIVES,
            "AC_vector_observations":len(variants)*len(FREQS)*4,"results":rows,
            "ideal_voltage_sources":True,"indicator_branch_included":False,"shared_package_coupling_qualified":False,
            "real_supply_impedance_qualified":False,"physical_PSRR_qualified":False,
            "whole_circuit_DSP_qualified":False,"original_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True)
    a=p.parse_args();checked_source(a.directory)
    m74=translate_linear_poly(model_bytes(a.tl074,TL074_SHA));m72=translate_linear_poly(model_bytes(a.tl072,TL072_SHA))
    print(json.dumps(measure(m74,m72),indent=2,allow_nan=False))
