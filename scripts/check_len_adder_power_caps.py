"""Original rail decoupling inventory and ideal-capacitor AC-only diagnostic.

All source capacitors and package power pins are accounted for. Independent
ideal bench voltage sources measure only decoupling admittance; neither real
supply impedance, capacitor ESR, power cable nor shared package coupling is
modeled. No physical qualification.
"""
import json
import math
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses

LEDGER=ROOT/"database/source-revision-audits/len-adder-scope-207.json"
FREQS=(20,125,1000,5000,10000,20000,40000)
CAPS={"C3":("10U","+12V","GND",10e-6),"C4":("10U","GND","-12V",10e-6),
      **{f"C{i}":("100N","+12V","GND",100e-9) for i in (5,7,9,11)},
      **{f"C{i}":("100N","GND","-12V",100e-9) for i in (6,8,10,12)}}
NODE={"+12V":"vp","-12V":"vn","GND":"0"}


def audit(ledger):
    c={v["ref"]:v for v in ledger}
    if len(c)!=52:raise ValueError("Complete source ledger required.")
    for ref,(value,a,b,_) in CAPS.items():
        if c[ref]["value"]!=value or c[ref]["contacts"]!={"1":a,"2":b}:
            raise ValueError("Decoupling value, rail or orientation differs.")
    for name,plus,minus in (("U1","4","11"),("U4","4","11"),("U2","8","4"),("U3","8","4")):
        if c[name]["contacts"][plus]!="+12V" or c[name]["contacts"][minus]!="-12V":
            raise ValueError("Original package supply pins differ.")
    return {"positive_f":sum(v[3] for v in CAPS.values() if "+12V" in v[1:3]),
            "negative_f":sum(v[3] for v in CAPS.values() if "-12V" in v[1:3])}


def deck(rail,driver,control=None):
    if rail not in (12,15) or driver not in ("positive","negative") or control not in (None,"omit_C5","change_C3"):
        raise ValueError("Explicit diagnostic boundary required.")
    rows=[".netlist",f"VPLUS vp 0 DC {rail} AC {int(driver=='positive')}",
          f"VMINUS vn 0 DC {-rail} AC {int(driver=='negative')}"]
    for ref,(value,a,b,cap) in CAPS.items():
        if control=="omit_C5" and ref=="C5":continue
        if control=="change_C3" and ref=="C3":cap=1e-6
        rows.append(f"{ref} {NODE[a]} {NODE[b]} {cap:.17g}")
    return "\n".join([*rows,".end",""])


def measure():
    caps=audit(json.loads(LEDGER.read_text())["ledger"])
    variants={f"{rail}-{drv}-{control}":deck(rail,drv,control) for rail in (12,15)
              for drv in ("positive","negative") for control in (None,"omit_C5","change_C3")}
    refs=ac_responses(variants,FREQS,probes=("vp","vn"),voltage_current_probes=("VPLUS","VMINUS"))
    rows=[]
    for rail in (12,15):
        for drv in ("positive","negative"):
            side=0 if drv=="positive" else 1
            expected=-2j*np.pi*np.asarray(FREQS)*caps[drv+"_f"]
            for control in (None,"omit_C5","change_C3"):
                out=np.asarray(refs[f"{rail}-{drv}-{control}"])
                y=out[:,2+side];other=out[:,3-side]
                err=float(np.max(abs(y-expected)))
                rows.append({"rail_v":rail,"driver":drv,"control":control,"max_ideal_reference_abs_error_a":err,
                             "max_other_rail_current_a":float(np.max(abs(other))),
                             "observed_small_signal_capacitance_f":[float(v) for v in (-y.imag/(2*np.pi*np.asarray(FREQS)))],
                             "matches_original_ideal_capacitance":err<=1e-10})
    return {"scope":"original_ideal_decoupling_admittance_only","cap_count":len(CAPS),"package_count":4,
            "capacitance":caps,"frequency_hz":FREQS,"AC_vector_observations":len(rows)*len(FREQS)*4,
            "results":rows,"real_supply_impedance_qualified":False,"capacitor_ESR_qualified":False,
            "package_coupling_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),indent=2,allow_nan=False))
