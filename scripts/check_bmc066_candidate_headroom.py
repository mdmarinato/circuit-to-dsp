"""Isolate translated TL072 loaded-output compression from input routing."""
import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc066_candidate_dc import candidate,run,model_bytes,translate_linear_poly,TL072_SHA
PREVIOUS=ROOT/"database/source-revision-audits/bmc066-candidate-dc-884.json"
REPLAY_LIMIT=1e-6

def measure(model_file):
    raw=PREVIOUS.read_bytes()
    original=json.loads(raw)
    model=translate_linear_poly(model_bytes(model_file,TL072_SHA))
    rows=[]
    for old in original["rows"]:
        if old.get("pass_all") is not False:
            continue
        actual=old["actual"]
        rail=old["forced_rail_v"]
        # Impose both previously measured input nodes independently. This removes
        # the original input source resistance and normal contact from the deck.
        got=run(candidate(rail,(True,True),actual[:2],(0.,0.),old["output_loads_ohm"],model))
        error=max(abs(a-b) for a,b in zip(got[2:],actual[2:]))
        rows.append({"original_rail_v":rail,"original_mask":old["patched_inputs"],
                     "original_source_ohm":old["source_ohm"],"original_limit_error_v":old["max_error_v"],
                     "forced_measured_inputs_v":actual[:2],"original_buffers_v":actual[2:4],
                     "isolated_buffers_v":got[2:4],"isolated_outputs_v":got[4:],
                     "original_input_error_v":max(abs(a-b) for a,b in zip(actual[:2],old["expected"][:2])),
                     "buffer_error_v":max(abs(a-b) for a,b in zip(actual[2:4],old["expected"][2:4])),
                     "isolated_replay_error_v":error,"pass_replay":error<=REPLAY_LIMIT})
    return {"scope":"BMC066_translated_model_only_forced_input_isolation_of_preexisting_numeric_refusals",
            "previous_receipt_sha256":sha256(raw).hexdigest(),"candidate_model_sha256":TL072_SHA,
            "original_numeric_refusals":len(rows),"original_rail_refusals":original["rail_refusals"],
            "original_limit_v":original["limit_v"],"isolation_limit_v":REPLAY_LIMIT,
            "isolation_passes":sum(r["pass_replay"] for r in rows),"rows":rows,
            "physical_headroom_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--model",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().model),sort_keys=True,separators=(",",":"),allow_nan=False))
