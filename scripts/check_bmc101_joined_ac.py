"""BMC101 conditional joined finite ideal AC path with both diode branches open."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc101_gain_conditioning import alternate
from scripts.check_bmc101_gain_ac import reference as first_reference
from scripts.check_bmc101_second_ac import reference as second_reference
from scripts.spice_decks import ac_responses

FRACTIONS=(.0,.031,.19,.43,.82,1.)
SOURCES=(330.,4700.,22000.)
LOADS=(2200.,47000.,220000.)
FREQS=(13,37,173,431,1234,4321,9999,17000,21000)
LIMIT=1e-7

def joined(fraction,source,load):
    first=alternate(fraction,source,"unit_transconductance_buffer")
    if first.count(".end")!=1:raise ValueError("Original first-stage deck changed")
    second=["Csecond out coupling .1u","Rinput2 coupling minus2 10k","Rfeedback2 minus2 out2 47k",
            "Gamp2 0 internal2 0 minus2 1","Ramp2 internal2 0 1e9","Ebuffer2 out2 0 internal2 0 1",
            "Rseries out2 aud 1k",f"Rload aud 0 {load}",".end",""]
    return first.replace(".end","\n".join(second))

def reference(fraction,source,load,f):
    vp,first=first_reference(fraction,source,f)
    second,aud=second_reference(0.,load,f)
    return vp,first,first*second,first*aud

def measure():
    prior=ROOT/"database/source-revision-audits/bmc101-gain-conditioning-899.json"
    prior_sha=sha256(prior.read_bytes()).hexdigest()
    if prior_sha!="99cad32518a49747bcf801ac30fe30044fbc880ec88f44defd614d015bc5b7f7":
        raise ValueError("Prior finite ideal diagnostic receipt changed")
    cases=list(itertools.product(FRACTIONS,SOURCES,LOADS))
    got=ac_responses({str(i):joined(*c)for i,c in enumerate(cases)},FREQS,probes=("plus","out","out2","aud"))
    rows=[]
    for i,case in enumerate(cases):
        for f,a in zip(FREQS,got[str(i)]):
            w=reference(*case,f);err=max(abs(x-y)for x,y in zip(a,w))
            rows.append({"electrical_fraction":case[0],"imposed_source_ohm":case[1],"load_ohm":case[2],"frequency_hz":f,
                         "actual":[[q.real,q.imag]for q in a],"expected":[[q.real,q.imag]for q in w],
                         "max_error_v_per_v":err,"pass":err<=LIMIT})
    return {"scope":"BMC101_conditional_joined_finite_ideal_gain_AC_both_diode_branches_forced_open",
            "conditioning_receipt_sha256":prior_sha,"rows":rows,"passes":sum(r["pass"]for r in rows),"limit_v_per_v":LIMIT,
            "observation_count":len(rows)*4,"original_first_stage_refusals_retained":True,
            "actual_capsule_TL074_clipping_envelope_and_hardware_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
