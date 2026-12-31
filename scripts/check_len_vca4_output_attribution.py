"""Attribute exact CP486 active and idle refusals using additional node probes.

The current drivers, translated TL074 macros, identical ideal normal choices
and source components are preserved; no new acceptance threshold or physical
claim. Additional observations separate the local output and finite reverse
coupling through the normal branch.
"""
import argparse,itertools,json,sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vca4_output_normals import MASKS,FREQS,deck,audit
from scripts.check_len_vca4_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
PRIOR_SHA="289dcaadc97c1444491b188abfb3c29a7e1a0cd9cb123297e0c99e9437ae1049"
PROBES=tuple(f"{base}{ch}" for base in ("out","trans","raw","sum") for ch in range(1,5))+tuple(f"{base}{ch}" for base in ("ninv","nraw") for ch in range(1,4))
def pair(z):return [float(z.real),float(z.imag)]

def measure(directory,model_path):
    raw=(ROOT/"database/source-revision-audits/len-vca4-output-normals-486.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Exact original receipt differs.")
    prior=json.loads(raw);audit(topology(directory));model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    cases=list(itertools.product(MASKS,range(1,5)))
    actual=ac_responses({str(i):deck(model,*v) for i,v in enumerate(cases)},FREQS,probes=PROBES)
    rows=[];max_replay=0.
    for old in prior["rows"]:
        mask=tuple(old["ideal_normal_closed"]);drive=old["forced_current_channel"];ch=old["output_channel"];f=old["hz"]
        values=dict(zip(PROBES,actual[str(cases.index((mask,drive)))][FREQS.index(f)]))
        z=values[f"out{ch}"];expected_replay=complex(*old["actual_complex"])
        max_replay=max(max_replay,float(abs(z-expected_replay)))
        if old["pass"]:continue
        r={"mask":mask,"drive":drive,"channel":ch,"hz":f,"original_zero_target":old["zero_target"],"original_pass":False}
        if old["zero_target"]:
            if ch>=4 or not mask[ch-1]:raise ValueError("Unexpected idle refusal outside closed normal branch.")
            local=values[f"raw{ch}"]*47000/48000;reverse=values[f"ninv{ch}"]*1000/48000
            r.update(actual_jack=pair(z),local_raw_contribution=pair(local),finite_normal_input_contribution=pair(reverse),
                jack_KCL_residual_v=float(abs(z-local-reverse)),normal_input_v=pair(values[f"ninv{ch}"]),
                finite_normal_input_contribution_magnitude_v=float(abs(reverse)))
        else:
            trans=values[f"trans{drive}"];tref=-50e-6*20000/(1+2j*np.pi*f*20000*100e-12)
            ratio=z/complex(*old["ideal_complex"])
            r.update(actual_jack=pair(z),transimpedance_phase_error_deg=float(np.angle(trans/tref,deg=True)),
                     total_signed_phase_error_deg=float(np.angle(ratio,deg=True)),
                     additional_output_chain_phase_deg=float(np.angle(ratio/(trans/tref),deg=True)),forward_normal_hops=ch-drive)
        rows.append(r)
    if max_replay>1e-12:raise ValueError("Exact earlier output observations changed by probing.")
    return {"scope":"actual_original_translated_TL074_output_refusal_node_attribution_only","prior_receipt_sha256":PRIOR_SHA,
      "max_original_output_replay_error_v":max_replay,"rows":rows,"original_refusals_preserved":True,
      "whole_circuit_DSP_qualified":False,"actual_SSI2164_gain_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
