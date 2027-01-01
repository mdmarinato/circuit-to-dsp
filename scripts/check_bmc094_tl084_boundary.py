"""Separate translated TL084 single-channel diagnostic; preserve native refusal."""
import argparse
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc094_tl084_source import verified_model, MODEL_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_bmc094_coupling_boundary import deck, reference, SHUNTS, FREQS
from scripts.check_bmc047_tl074_boundary import compare, DB_LIMIT, PHASE_LIMIT, NULL_LIMIT
from scripts.check_super_vcas_slider_cv import segment
from scripts.spice_decks import ac_responses

PRIOR = "ec7b7530015df986f1fd2c9ec7e21b874231bcff782265cd6a1f6e9860b4d5cb"
TRIMS = (50000.,10000.)
FRACTIONS = (0.,.5,1.)
SOURCE_R = (0.,1000.)
LOADS = (600.,10000.)
RAILS = (15.,12.)
FREQS_EXT = (*FREQS,40000,60000)
PROBES = ("trim","srcp","srcn","outp","outn")


def translated(model,trim,f,rs,load,shunts,rail):
    legs = [line for line in deck((1.,-1.),load,shunts).splitlines()[1:]
            if line and line!=".end" and not line.startswith("Vdrive")]
    return "\n".join([".netlist","Vinput input 0 AC 1",segment("source","input","jack",rs),
                       "Rinput jack trim 68k",segment("rheo","trim","0",trim*f),
                       f"Vplus vp 0 {rail}",f"Vminus vn 0 {-rail}",
                       "Xbuffer trim srcp vp vn srcp TL084",
                       "Rinv srcp minus 10k","Rfb srcn minus 10k","Xinvert 0 minus vp vn srcn TL084",
                       *legs,*model.strip().splitlines(),".end",""])


def ideal(trim,f,rs,load,shunts,hz):
    gain=trim*f/(68000+rs+trim*f)
    out=reference((gain,-gain),load,shunts,hz)
    return [complex(gain),complex(gain),complex(-gain),*out]


def measure(directory):
    raw=(ROOT/"database/source-revision-audits/bmc094-tl084-source-712.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:
        raise ValueError("Original engine refusal receipt differs")
    model=translate_linear_poly(verified_model(directory))
    conditions=list(itertools.product(TRIMS,FRACTIONS,SOURCE_R,LOADS,SHUNTS,RAILS))
    values=ac_responses({str(i):translated(model,*c)for i,c in enumerate(conditions)},FREQS_EXT,probes=PROBES)
    rows=[]
    for i,(trim,f,rs,load,shunts,rail)in enumerate(conditions):
        for hz,actual in zip(FREQS_EXT,values[str(i)]):
            expected=ideal(trim,f,rs,load,shunts,hz)
            checks=[compare(a,b) for a,b in zip(actual,expected)]
            rows.append({"trim_total_ohm":trim,"fraction":f,"source_resistance_ohm":rs,"load_ohm":load,
                         "side_shunts_ohm":shunts,"rail_v":rail,"frequency_hz":hz,
                         "actual":[[z.real,z.imag]for z in actual],
                         "ideal":[[z.real,z.imag]for z in expected],"checks":checks,
                         "pass":all(k["pass"]for k in checks)})
    return {"scope":"BMC094_visible_single_template_translated_TL084_family_AC",
            "model_sha256":MODEL_SHA,"native_refusal_receipt_sha256":PRIOR,
            "translation":"exact_two_linear_POLY_statements_only",
            "nominal_model_rail_v":15,"12v_is_extrapolation_diagnostic":True,
            "limits":{"gain_db":DB_LIMIT,"phase_deg":PHASE_LIMIT,"null_v_per_v":NULL_LIMIT},
            "rows":rows,"passes":sum(r["pass"]for r in rows),
            "null_cases":sum(r["fraction"]==0 for r in rows),
            "null_passes":sum(r["fraction"]==0 and r["pass"]for r in rows),
            "actual_TL084_package_and_rails_qualified":False,"whole_circuit_DSP_qualified":False,
            "physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
