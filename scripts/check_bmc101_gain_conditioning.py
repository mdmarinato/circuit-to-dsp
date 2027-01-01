"""Equivalent finite ideal first-stage solver stamps, not a new physical model."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc101_gain_ac import deck,reference,FRACTIONS,SOURCES,FREQS,LIMIT
from scripts.spice_decks import ac_responses
PREVIOUS=ROOT/"database/source-revision-audits/bmc101-gain-ac-892.json"
PREVIOUS_SHA="ec7423685ff450c7b1678e74453eb0e350c9e738ccf0e560b3d3b7e582edd721"
STAMP="Eamp out 0 plus minus 1000000000.0"
ALTERNATIVES={
    "original":STAMP,
    "unit_transconductance_buffer":"Gamp 0 internal plus minus 1\nRamp internal 0 1e9\nEbuffer out 0 internal 0 1",
    "unity_then_gain":"Eamp internal 0 plus minus 1\nEbuffer out 0 internal 0 1e9",
    "split_gain_1e4_1e5":"Eamp internal 0 plus minus 10000\nEbuffer out 0 internal 0 100000",
}

def alternate(fraction,source,variant):
    original=deck(fraction,source)
    if original.count(STAMP)!=1:raise ValueError("Original finite ideal stamp changed")
    return original.replace(STAMP,ALTERNATIVES[variant])

def measure():
    raw=PREVIOUS.read_bytes()
    if sha256(raw).hexdigest()!=PREVIOUS_SHA:raise ValueError("Original receipt changed")
    old=json.loads(raw)
    cases=list(itertools.product(FRACTIONS,SOURCES))
    rows=[]
    for variant in ALTERNATIVES:
        got=ac_responses({str(i):alternate(*case,variant) for i,case in enumerate(cases)},FREQS,probes=("plus","out"))
        for i,(fraction,source) in enumerate(cases):
            for f,actual in zip(FREQS,got[str(i)]):
                want=reference(fraction,source,f)
                errors=[abs(a-b) for a,b in zip(actual,want)]
                rows.append({"variant":variant,"electrical_fraction":fraction,"source_ohm":source,"frequency_hz":f,
                             "input_error_v_per_v":errors[0],"output_error_v_per_v":errors[1],"pass":max(errors)<=LIMIT})
    totals={v:{"passes":sum(r["pass"]for r in rows if r["variant"]==v),
               "max_error_v_per_v":max(max(r["input_error_v_per_v"],r["output_error_v_per_v"])for r in rows if r["variant"]==v)}
            for v in ALTERNATIVES}
    return {"scope":"BMC101_equivalent_finite_ideal_solver_stamp_conditioning_not_physical_qualification",
            "original_receipt_sha256":PREVIOUS_SHA,"original_passes":old["passes"],"original_refusals":len(old["rows"])-old["passes"],
            "limit_v_per_v":LIMIT,"rows":rows,"totals":totals,"same_finite_voltage_gain":1e9,
            "original_refusals_preserved":True,"actual_TL074_or_full_path_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
