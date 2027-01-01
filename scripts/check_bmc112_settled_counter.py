"""Settled CD4024 address words under source-wired bit windows, not ripple timing."""
import json
from pathlib import Path
from hashlib import sha256
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc112_cmos_candidates import COUNTER,MUX
PRIORS={"bmc112-signal-roles-1032.json":"4a6874d419a6f30da4e64b20ff81d43148c8eab7533d94037208f13bf05b4de5",
        "bmc112-cmos-candidates-1033.json":"5a0f3f758f026fc6540615c36f77e158650ee8063c1817399691a6dba93e7152"}
def address(n,roles):
    q={f"Q{i+1}":(n>>i)&1 for i in range(7)}
    return [sum(q[roles[str(d)][pin]]*(2**i)for i,pin in enumerate(("11","10","9")))for d in (1,2,4,8)]
def trace(events,roles):
    count=0;previous=0;rows=[]
    for clock,reset in events:
        if reset:count=0
        elif previous==1 and clock==0:count=(count+1)%128
        previous=clock
        actual=address(count,roles);expected=[count//d%8 for d in (1,2,4,8)]
        rows.append({"clock_cmos":clock,"reset_cmos":reset,"settled_count":count,"address":actual,"expected":expected,"match":actual==expected})
    return rows
def event_sequences():
    full=[(0,1),(0,0)]+[(s,0)for _ in range(128)for s in (1,0)]
    reset=[(0,1),(1,1),(0,1),(0,0)]+[(s,0)for _ in range(19)for s in (1,0)]+[(1,1),(0,1),(0,0)]+[(s,0)for _ in range(7)for s in (1,0)]
    return {"full_7_bit_wrap":full,"held_and_midcycle_reset":reset}
def measure():
    priors={}
    for name,digest in PRIORS.items():
        raw=(ROOT/"database/source-revision-audits"/name).read_bytes()
        if sha256(raw).hexdigest()!=digest:raise ValueError("Prior source evidence differs")
        priors[name]=json.loads(raw)
    roles=priors["bmc112-signal-roles-1032.json"]["mux_visible_signal_pins"]
    rows={name:trace(events,roles)for name,events in event_sequences().items()}
    full=rows["full_7_bit_wrap"]
    paired=[q["address"]for q in full if q["clock_cmos"]==0 and not q["reset_cmos"]][:64]
    ordered={(a[0],a[3])for a in paired}
    return {"scope":"BMC112_settled_binary_counter_and_original_mux_address_windows",
        "rows":rows,"address_scalar_comparisons":sum(len(v)*4 for v in rows.values()),
        "all_addresses_match":all(q["match"]for v in rows.values()for q in v),
        "wrap_count":full[-1]["settled_count"],"ordered_div1_div8_pairs_first64":len(ordered),
        "equal_address_count_first64":sum(a==b for a,b in ordered),
        "actual_clock_reset_ripple_and_switch_timing_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
