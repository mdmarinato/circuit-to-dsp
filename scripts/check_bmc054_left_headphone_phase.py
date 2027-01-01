"""Holdout load/frequency sweep of translated left headphone candidate phase."""
import argparse
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_left_headphone_candidate import candidate,reference,PROBES,compare,TL074_SHA,model_bytes,translate_linear_poly
from scripts.spice_decks import ac_responses
PRIOR=ROOT/"database/source-revision-audits/bmc054-left-headphone-candidate-916.json"
PRIOR_SHA="80eb8995f2d27c25a17989a855076280408ff39c31e6818b594c1078e272d903"
FRACTIONS=(.25,.75)
LOADS=(16.,18.,20.,24.,32.)
FREQS=(14000,16000,17000,18000,19000,20000,21000,22000)
RAILS=(12.,15.)
def measure(tl074):
    raw=PRIOR.read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Prior refusals changed")
    prior=json.loads(raw)
    model=translate_linear_poly(model_bytes(tl074,TL074_SHA))
    cases=list(itertools.product(RAILS,FRACTIONS,LOADS))
    got=ac_responses({str(i):candidate(*c,model)for i,c in enumerate(cases)},FREQS,probes=PROBES)
    rows=[]
    for i,(rail,frac,load)in enumerate(cases):
        for f,a in zip(FREQS,got[str(i)]):
            w=reference(frac,load,f);checks=[compare(x,y)for x,y in zip(a,w)]
            # Transfer from candidate buffer to output compared with the literal passive branch.
            passive_err=abs(a[2]/a[1]-w[2]/w[1])
            rows.append({"rail_v":rail,"volume_fraction":frac,"imposed_load_ohm":load,"frequency_hz":f,
                         "checks":checks,"pass":all(q["pass"]for q in checks),"passive_transfer_error":passive_err})
    return {"scope":"BMC054_left_headphone_translated_candidate_load_frequency_holdout_phase_diagnostic",
            "prior_receipt_sha256":PRIOR_SHA,"original_refusals_retained":len(prior["rows"])-prior["passes"],
            "candidate_model_sha256":TL074_SHA,"rows":rows,"passes":sum(q["pass"]for q in rows),
            "limits":prior["limits"],"maximum_passive_transfer_error":max(q["passive_transfer_error"]for q in rows),
            "physical_impedance_current_drive_or_right_headphone_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tl074",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
