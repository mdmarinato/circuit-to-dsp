"""Selected actual longer impulse tail attribution, no fit or threshold change."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_audiout_coherent_discrete import capture,source,candidates,FREQS,PORTS,PROBES,FRACTIONS,FIXTURES,LOADS,expand,loaded,vendor_deck,source_review,model_bytes,TL072_SHA,TL074_SHA,translate_linear_poly
from scripts.check_len_mixer2_discrete import verdict
from scripts.spice_decks import ac_responses

# Fixed selected configuration, both rates and both basis inputs; no search.
RATE_COUNTS={48000:(32768,262144),384000:(32768,262144,1048576)}


def measure(directory,path72,path74):
    if source_review(directory)["coverage"]["observed_contact_count"]!=199:raise ValueError("Original source ledger differs.")
    fits=candidates();m72=translate_linear_poly(model_bytes(path72,TL072_SHA));m74=translate_linear_poly(model_bytes(path74,TL074_SHA))
    q=FRACTIONS[0];rail=12;fixture=FIXTURES[1]
    rows=[];hosts=[]
    for rate,counts in RATE_COUNTS.items():
        mapped=[float(rate/np.pi*np.tan(np.pi*f/rate)) for f in FREQS]
        grid=sorted(set(FREQS)|{f for f in mapped if f<=40000})
        actual=ac_responses({str(d):loaded(vendor_deck(m72,m74,(True,True),q,d,LOADS[0],rail),fixture) for d in range(2)},grid,probes=PROBES)
        src=source(fits,rail,q,fixture,rate)
        js,native=capture(src,n=counts[-1])
        for n in counts:
            stat={"rate":rate,"samples":n,"seconds":n/rate}
            for name,trace in (("JS",js),("native",native)):
                stat[name+"_final64_v"]=float(np.max(abs(trace[:,n-64:n,:])))
                stat[name+"_final64_common_v"]=float(np.max(abs(trace[:,n-64:n,[3,7]])))
            hosts.append(stat)
            angle=np.exp(-2j*np.pi*np.outer(np.asarray(FREQS)/rate,np.arange(n)))
            for drv in range(2):
                ref=expand(np.asarray(actual[str(drv)]))
                for k,f in enumerate(FREQS):
                    if mapped[k]>40000:continue
                    for p,port in enumerate(PORTS):
                        row={"rate":rate,"samples":n,"driver":drv,"port":port,"hz":f,"mapped_hz":mapped[k]}
                        target=ref[drv][grid.index(mapped[k]),p]
                        for name,trace in (("JS",js),("native",native)):
                            v=angle[k]@trace[drv,:n,drv*4+p]
                            row[name]=verdict(v,target,True)
                        rows.append(row)
            del angle
    return {"scope":"selected_actual_extended_impulse_tail_translated_audiout_line_only",
            "rail_v":rail,"pot_resistance_fractions":q,"load_fixture_ohm":fixture,
            "rate_sample_counts":RATE_COUNTS,"hosts":hosts,"observations":rows,
            "refit":False,"actual_lm4808_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl072",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.tl072,a.tl074),separators=(",",":"),allow_nan=False))
