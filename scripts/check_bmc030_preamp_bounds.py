"""BMC030 conditional necessary rail bounds for the high-gain input stage."""
import argparse
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc030_intake import pinned
from scripts.check_bmc030_preamp_ac import deck,reference,PROBES
from scripts.spice_decks import ac_responses
SWITCH=(False,True)
FRACTIONS=(.003,.037,.31,.93)
SOURCES=(500.,5000.)
PEAKS=(.01,.1,1.)
RAILS=(12.,15.)
FREQS=(20,1000,10000)
LOAD=100000.
LIMIT=1e-6
def measure(directory):
    d=pinned(directory);conditions=list(itertools.product(SWITCH,FRACTIONS,SOURCES,PEAKS))
    decks={str(i):deck(closed,fraction,rs,LOAD).replace("AC 1",f"AC {peak:.17g}",1)
           for i,(closed,fraction,rs,peak)in enumerate(conditions)}
    measured=ac_responses(decks,FREQS,probes=PROBES);rows=[]
    for i,(closed,fraction,rs,peak)in enumerate(conditions):
        for hz,a in zip(FREQS,measured[str(i)]):
            want=[peak*x for x in reference(closed,fraction,rs,LOAD,hz)]
            maxinternal=max(abs(want[1]),abs(want[2]))
            error=max(abs(x-y)for x,y in zip(a,want))
            for rail in RAILS:
                row={"switch_closed":closed,"gain_electrical_fraction":fraction,"source_ohm":rs,"imposed_input_peak_v":peak,
                     "frequency_hz":hz,"forced_rail_peak_v":rail,"ideal_internal_peak_v":float(maxinternal)}
                if maxinternal>=rail:row.update(status="refused_necessary_rail_bound")
                else:row.update(status="eligible_conditional_small_signal",max_error_v=float(error),pass_all=error<=LIMIT)
                rows.append(row)
    eligible=[q for q in rows if "pass_all"in q]
    return {"scope":"BMC030_conditional_high_gain_preamp_necessary_rail_envelope_holdout",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,
            "tested":len(eligible),"passes":sum(q["pass_all"]for q in eligible),
            "necessary_rail_refusals":len(rows)-len(eligible),"limit_v":LIMIT,
            "linear_diagnostic_exceeds_rail_not_physical_output":True,"actual_TL074_headroom_or_clipping_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
