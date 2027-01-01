"""Map visible BMC115 symbol roles onto prior pinned candidate TO-92 data only."""
import json
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def measure():
    path=ROOT/"database/source-revision-audits"
    src=(path/"bmc115-visible-roles-1064.json").read_bytes()
    candidate=(path/"bmc080-bjt-candidates-769.json").read_bytes()
    logical=json.loads(src)["BJT_logical_roles"];cand=json.loads(candidate)
    if cand["candidate_pin_roles"]!={"1":"E","2":"B","3":"C"}:raise ValueError("Candidate pin assignment differs")
    if set(logical)!={"left","right","sink","control"}:raise ValueError("Visible population differs")
    pins={key:{number:value[role]for number,role in cand["candidate_pin_roles"].items()}for key,value in logical.items()}
    limits=cand["minimum_documented_gain_test_collector_current_a"]
    graph=json.loads((path/"len-mixer2-detector-evidence-261.json").read_text())["diode_family_typical_low_current_graph"]
    bounds=[graph[0]["current_a"],graph[-1]["current_a"]]
    return {"scope":"BMC115_visible_symbol_roles_mapped_to_prior_pinned_onsemi_TO92_candidate",
         "source_review_sha256":sha256(src).hexdigest(),"candidate_receipt_sha256":sha256(candidate).hexdigest(),
         "candidate_pdf_sha256":cand["candidate_pdf_sha256"],"candidate_pin_roles":cand["candidate_pin_roles"],
         "candidate_numbered_only":pins,"control_collector_role":pins["control"]["3"],
         "minimum_candidate_gain_test_a":limits,"family_diode_graph_domain_a":bounds,
         "single_column_graph_below_first_gain_test":bounds[0]<limits,"candidate_gain_condition":"VCE magnitude 1 V, 25 C",
         "fitted_manufacturer_and_numbered_board_connectivity_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
