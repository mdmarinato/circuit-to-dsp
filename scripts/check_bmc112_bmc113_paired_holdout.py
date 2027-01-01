"""Settled synthetic BMC112 address pairs driving scoped BMC113 arithmetic."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc113_selector_states import reference as select_ref,deck as select_deck,PROBES as SELECT_PROBES,spice
from scripts.check_bmc113_joined_arithmetic import reference as join_ref,deck as join_deck,PROBES as ARITH_PROBES
from scripts.check_bmc113_arithmetic_dc import reference as arithmetic,deck as arith_deck
PRIOR_SHA="97be189837a025223339e27516fa597e974ee89c42e259ee5a292827fd2156c1"
LIMIT=1e-7
LEVELS=tuple(.25+.5*i for i in range(8))
DROP=.5
def measure():
    raw=(ROOT/"database/source-revision-audits/bmc112-settled-counter-1034.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Earlier settled address receipt differs")
    full=json.loads(raw)["rows"]["full_7_bit_wrap"]
    count=[q for q in full if q["clock_cmos"]==0 and not q["reset_cmos"]][:64]
    rows=[]
    for q,load in itertools.product(count,(10000.,100000.)):
        a,b=[LEVELS[q["address"][i]]for i in (0,3)]
        if a==b:
            w=arithmetic(a,b,load);g=spice(arith_deck(a,b,load),ARITH_PROBES)
            rows.append({"settled_count":q["settled_count"],"jack_source_v":[a,b],"load_ohm":load,"tie":True,
                "arithmetic_numeric_pass":max(abs(x-y)for x,y in zip(w,g))<=LIMIT,
                "ABS_DIF_state_refused":True,"selector_single_branch_refused":True})
            continue
        w=join_ref(a,b,DROP,load)
        g=spice(join_deck(a,b,DROP,load),(*ARITH_PROBES,"m","raw","half","s","amp","out","i(von)"))
        branches={}
        for k in ("HIGH","LOW"):
            sr=select_ref(a,b,k,DROP,load);actual=spice(select_deck(a,b,k,DROP,load),SELECT_PROBES)
            branches[k]={"expected":sr,"actual":actual,"numeric_pass":max(abs(x-y)for x,y in zip(sr,actual))<=LIMIT,
                "forward_condition":actual[-1]>=0}
        rows.append({"settled_count":q["settled_count"],"jack_source_v":[a,b],"load_ohm":load,"tie":False,
            "arithmetic_numeric_pass":max(abs(x-y)for x,y in zip(w,g))<=LIMIT and g[-1]>=0,"actual_abs_amp_v":g[-3],
            "literal_abs_half_v":abs(a-b)/2,"prose_abs_v":abs(a-b),"branches":branches})
    return {"scope":"BMC112_settled_address_synthetic_jack_levels_BMC113_scoped_arithmetic_no_physical_coupling",
        "prior_sha256":PRIOR_SHA,"imposed_step_levels_v":LEVELS,"rows":rows,
        "arithmetic_passes":sum(q["arithmetic_numeric_pass"]for q in rows),"tie_cases":sum(q["tie"]for q in rows),
        "selector_numeric_passes":sum(b["numeric_pass"]for q in rows if not q["tie"]for b in q["branches"].values()),
        "LOW_current_refusals_by_load":{str(l):sum(not q["branches"]["LOW"]["forward_condition"]for q in rows if not q["tie"]and q["load_ohm"]==l)for l in (10000.,100000.)},
        "actual_coupled_hardware_and_clock_timing_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
