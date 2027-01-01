"""Isolate translated sum-stage compression from the preceding gain stages."""
import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_candidate_dc import model_bytes,translate_linear_poly,TL074_SHA
from scripts.check_bmc054_line_mix import deck,spice
PRIOR=ROOT/"database/source-revision-audits/bmc054-candidate-dc-921.json"
PRIOR_SHA="6785ed6f8229993da41a549d6541ae91209222a02b46e8b5b4bffc1ee843cfe3"
LIMIT=1e-6
PROBES=("LBUSS","RBUSS","mixL","mixR","LO","RO")
def isolated(profile,drive,loads,rail,forced_channels,model):
    lines=[]
    for line in deck(profile,drive,loads)[1:-2]:
        name=line.split()[0]
        if name.startswith(("RpL","RpR","VshortpL","VshortpR","Rmix","RfbL","RfbR","Rline","Rload")):lines.append(line)
        elif name.startswith(("GampL","GampR","RampL","RampR","EbufferL","EbufferR")):continue
    # segment() emits either an R or a V for endpoints; require every original pan
    # branch and mix resistor, including electrically zero-Ohm track pieces.
    if sum(s.startswith("Rmix") for s in lines)!=8 or sum(s.startswith(("RpL","RpR","VshortpL","VshortpR")) for s in lines)!=16:
        raise ValueError("Original eight pan resistor pairs or summing resistors missing")
    return ["BMC054 imposed measured upstream channel values",*lines,
            *[f"Vchan{i} channel{i} 0 {v}"for i,v in enumerate(forced_channels,1)],
            f"Vp vp 0 {rail}",f"Vn vn 0 {-rail}",
            "XL 0 LBUSS vp vn mixL TL074","XR 0 RBUSS vp vn mixR TL074",
            *model.strip().splitlines(),".op",".end"]
def measure(tl074):
    raw=PRIOR.read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Original DC receipt differs")
    prior=json.loads(raw);m=translate_linear_poly(model_bytes(tl074,TL074_SHA));rows=[]
    for q in prior["rows"]:
        if q.get("numeric_pass")is not False:continue
        orig=q["actual"];got=spice(isolated(q["profile"],q["input_v"],q["load_ohm"],q["forced_rail_v"],orig[:4],m),PROBES)
        err=max(abs(x-y)for x,y in zip(got,orig[4:]))
        rows.append({"original_rail_v":q["forced_rail_v"],"original_max_error_v":q["max_error_v"],
                     "original_line_loads_ohm":q["load_ohm"],"forced_measured_channels_v":orig[:4],
                     "original_channel_max_error_v":max(abs(x-y)for x,y in zip(orig[:4],q["ideal_expected"][:4])),
                     "original_mix_max_error_v":max(abs(x-y)for x,y in zip(orig[6:8],q["ideal_expected"][6:8])),
                     "original_bus_mix_line_v":orig[4:],"isolated_bus_mix_line_v":got,
                     "isolated_replay_error_v":err,"pass_replay":err<=LIMIT})
    return {"scope":"BMC054_translated_candidate_sum_stage_isolation_for_original_DC_numeric_refusals",
            "prior_receipt_sha256":PRIOR_SHA,"candidate_model_sha256":TL074_SHA,"rows":rows,
            "original_numeric_refusals":len(rows),"original_rail_refusals":prior["rail_refusals"],
            "original_limit_v":prior["limit_v"],"isolation_limit_v":LIMIT,"isolation_passes":sum(q["pass_replay"]for q in rows),
            "physical_output_headroom_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tl074",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
