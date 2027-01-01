"""Original attenuverter with translated TL074 family and conditional VCA passive load."""
import argparse,json,itertools,sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_attenuverter import reference,segment,FRACTIONS
from scripts.check_super_vcas_intake import pinned
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses

FREQS=(20,100,440,1000,5000,10000,20000,40000,60000)
LOADS=(100.,10000.)
PROBES=("amp","vcain","captop")
DB_LIMIT=.1
PHASE_LIMIT=2.
NULL_LIMIT=.001
DC_RECEIPT_SHA="0c3bef89768966c67fa3933618e9b8d3cad903ebc76fb55deaf02156e1a0516b"

def deck(model,f,load,*,wrong=False):
    return "\n".join([".netlist","Vdrive src 0 AC 1","Rsource src jack 1k",
            segment("potTop","jack","wiper",10000*(1-f)),segment("potBottom","wiper","0",10000*f),
            "R27 jack wiper 100k","R30 wiper 0 100k","R22 jack minus 100k","R23 amp minus 100k",
            "Vplus vp 0 12","Vminus vn 0 -12","Xamp wiper minus vp vn amp TL074",
            "R24 amp vcain 30k",f"R28 vcain captop {'500'if wrong else '510'}","C14 captop 0 560p",
            f"Rforced vcain 0 {load:.17g}",*model.strip().splitlines(),".end",""])

def ideal(f,load,freq):
    amp=reference(f,1.,1000.)[2]
    zc=1/(2j*np.pi*freq*560e-12)
    zsh=510+zc
    z=1/(1/load+1/zsh)
    vcain=amp*z/(30000+z)
    return (complex(amp),vcain,vcain*zc/zsh)

def compare(observed,expected):
    if expected==0:
        error=float(abs(observed))
        return {"null_error_V":error,"error_db":None,"error_deg":None,"pass":error<=NULL_LIMIT}
    ratio=observed/expected
    if ratio==0:return {"null_error_V":None,"error_db":None,"error_deg":None,"pass":False}
    db=float(abs(20*np.log10(abs(ratio))));deg=float(abs(np.angle(ratio,deg=True)))
    return {"null_error_V":None,"error_db":db,"error_deg":deg,"pass":db<=DB_LIMIT and deg<=PHASE_LIMIT}

def measure(directory,tl074):
    pinned(directory)
    dc=(ROOT/"database/source-revision-audits/super-vcas-attenuverter-635.json").read_bytes()
    if sha256(dc).hexdigest()!=DC_RECEIPT_SHA:raise ValueError("Exact original DC audit differs")
    model=translate_linear_poly(model_bytes(tl074,TL074_SHA))
    conditions=list(itertools.product(FRACTIONS,LOADS))
    data=ac_responses({str(i):deck(model,f,l)for i,(f,l)in enumerate(conditions)},FREQS,probes=PROBES)
    rows=[]
    for i,(f,l) in enumerate(conditions):
        for freq,observed in zip(FREQS,data[str(i)]):
            want=ideal(f,l,freq)
            checks=[compare(o,w)for o,w in zip(observed,want)]
            rows.append({"electrical_fraction":f,"forced_VCA_signal_input_load_ohm":l,"frequency_Hz":freq,
                         "actual_complex_V_per_V":[[z.real,z.imag]for z in observed],
                         "ideal_complex_V_per_V":[[z.real,z.imag]for z in want],
                         "observation_checks":checks,"pass":all(c["pass"]for c in checks)})
    wrong=ac_responses({"wrong":deck(model,1.,10000.,wrong=True)},(60000,),probes=PROBES)["wrong"][0]
    original=data[str(conditions.index((1.,10000.)))][-1]
    mutation=float(max(abs(np.asarray(wrong)-original)))
    if mutation<=1e-8:raise ValueError("500 ohm manufacturer substitution escaped")
    return {"scope":"VCAs_original_attenuverter_TL074_family_AC_and_hypothetical_VCA_signal_load",
            "manufacturer_TL074_model_sha256":TL074_SHA,"prior_DC_receipt_sha256":DC_RECEIPT_SHA,
            "probes":PROBES,"limits":{"dB":DB_LIMIT,"phase_deg":PHASE_LIMIT,"center_null_V_per_V":NULL_LIMIT},
            "cases":len(rows),"passes":sum(r["pass"]for r in rows),
            "observation_passes":sum(c["pass"]for r in rows for c in r["observation_checks"]),
            "center_cases":sum(r["electrical_fraction"]==.5 for r in rows),
            "center_passes":sum(r["electrical_fraction"]==.5 and r["pass"]for r in rows),
            "rows":rows,"manufacturer_500_instead_of_original_510_mutation_V_per_V":mutation,
            "actual_TL074PW_grade_and_signal_input_impedance_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
