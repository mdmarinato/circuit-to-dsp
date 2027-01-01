"""Explicit ideal comparator decisions outside a numerical tie guard, not physical TL074."""
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc059_mix_states import SCENARIOS,deck as mix_deck,PROBES,spice,LIMIT
GUARD=1e-7
ORDERS=("top_greater","bottom_greater","equal")
def deck(thresholds,v,bits,scenario):
    raw=mix_deck(bits,scenario)
    body=[l for l in raw[1:]if not l.startswith("Vdrive")]
    low,high=scenario[2:4]
    lines=["BMC059 ideal comparator decision diagnostic",f"Vsig sig 0 {v:.17g}"]
    for j,t in enumerate(thresholds):
        lines += [f"Vth{j} th{j} 0 {t:.17g}",f"Bcmp{j} c{j} 0 V=ternary_fcn(V(sig)>V(th{j}),{high},{low})"]
    return lines+body
def measure():
    control=(ROOT/"database/source-revision-audits/bmc059-threshold-controls-951.json").read_bytes()
    mix=(ROOT/"database/source-revision-audits/bmc059-mix-states-952.json").read_bytes()
    r=json.loads(control);m=json.loads(mix);rows=[]
    for scenario in SCENARIOS:
        supply=scenario[0]
        basis={tuple(q["bits_top_to_bottom"]):q["actual_v"]for q in m["rows"]if q["nominal_supply_v"]==supply}
        for order in ORDERS:
            c=next(q for q in r["rows"]if q["forced_filtered_rail_v"]==supply and q["threshold_order"]==order)
            thresholds=c["expected_v"][-7:]
            # Tie refusal applies to every threshold (including simultaneous ties).
            values=sorted(set(v+offset for v in thresholds for offset in (-.001,0.,.001)))
            for v in values:
                margins=[v-t for t in thresholds]
                tied=[j for j,d in enumerate(margins)if abs(d)<=GUARD]
                row={"nominal_supply_v":supply,"threshold_order":order,"thresholds_v":thresholds,"input_v":v,"near_tie_contacts":tied}
                if tied:
                    row.update({"status":"refused_numerical_tie","bits":None,"actual_v":None,"pass":False})
                else:
                    bits=tuple(int(d>0)for d in margins);expected=basis[bits];actual=spice(deck(thresholds,v,bits,scenario),PROBES)
                    err=max(abs(a-b)for a,b in zip(expected,actual))
                    row.update({"status":"ideal_decision","bits":bits,"actual_v":actual,"max_error_v":err,"pass":err<=LIMIT})
                rows.append(row)
    return {"scope":"BMC059_ideal_threshold_decisions_with_explicit_numerical_tie_refusal",
            "control_receipt_sha256":sha256(control).hexdigest(),"mix_receipt_sha256":sha256(mix).hexdigest(),
            "rows":rows,"passes":sum(q["pass"]for q in rows),"tie_refusals":sum(q["status"]=="refused_numerical_tie"for q in rows),
            "numerical_tie_guard_v":GUARD,"limit_v":LIMIT,
            "guard_not_physical_comparator_offset_or_hysteresis":True,
            "actual_comparator_dynamics_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
