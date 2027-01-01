"""Original BMC066 rail RC with both documented bypass values."""
import json
import math
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses
LEDGER=ROOT/"database/source-revision-audits/bmc066-visible-connectivity-880.json"
INTAKE=ROOT/"database/source-revision-audits/bmc066-intake-879.json"
FREQS=(20,100,1000,5000,10000,20000,40000,100000,1000000)
LIMIT=1e-10

def deck(rail,side,bypass):
    return "\n".join([".netlist",f"Vpositive ep 0 DC {rail} AC {int(side==0)}",f"Vnegative en 0 DC {-rail} AC {int(side==1)}",
        "Rpositive ep vp 10","Rnegative en vn 10","Cpositive vp 0 10u","Cnegative 0 vn 10u",
        f"Cbp vp 0 {bypass:.17g}",f"Cbn vn 0 {bypass:.17g}",".end",""])

def measure():
    a,b=LEDGER.read_bytes(),INTAKE.read_bytes()
    ledger,original=json.loads(a),json.loads(b)
    assert ledger["resistors"][-2:]==[["positive_filter",10,"external_vp","vp"],["negative_filter",10,"external_vn","vn"]]
    assert ledger["capacitors"]==[["positive_bulk",1e-5,"vp","gnd",True],["negative_bulk",1e-5,"gnd","vn",True],["positive_bypass",1e-8,"vp","gnd",False],["negative_bypass",1e-8,"vn","gnd",False]]
    conflicting=original["power_bypass_discrepancy"]
    assert conflicting=={"BOM_f":1e-7,"actual_fitted":None,"drawing_and_prose_f":1e-8}
    cases=[(rail,side,label,cap) for rail in (12,15) for side in (0,1)
           for label,cap in (("schematic_prose",1e-8),("BOM",1e-7))]
    out=ac_responses({str(i):deck(rail,side,cap) for i,(rail,side,label,cap) in enumerate(cases)},FREQS,probes=("vp","vn"))
    rows=[]
    for i,(rail,side,label,cap) in enumerate(cases):
        for f,response in zip(FREQS,out[str(i)]):
            expected=1/(1+2j*math.pi*f*10*(1e-5+cap))
            errors=[abs(response[side]-expected),abs(response[1-side])]
            rows.append({"rail_v":rail,"driven_rail":side,"branch":label,"bypass_f":cap,"frequency_hz":f,
                         "expected":[expected.real,expected.imag],"actual_driven":[response[side].real,response[side].imag],
                         "max_error":max(errors),"pass":max(errors)<=LIMIT})
    return {"scope":"BMC066_conditional_unloaded_ideal_rail_RC_two_conflicting_source_alternatives",
            "connectivity_receipt_sha256":sha256(a).hexdigest(),"intake_receipt_sha256":sha256(b).hexdigest(),
            "rows":rows,"passes":sum(r["pass"] for r in rows),"limit_v_per_v":LIMIT,
            "actual_bypass_f":None,"actual_supply_and_package_coupling_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
