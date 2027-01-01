"""Conditional TL074/TL072-family AC evaluation of the visible BMC049 single board."""
import argparse,itertools,json,sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_bmc049_mixer_dc import deck,reference,PROBES,INPUTS
from scripts.check_bmc047_tl074_boundary import compare
from scripts.check_len_adder_signal_reference import model_bytes,TL072_SHA,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses

PRIOR="c4312ff3ce0eff3813bb0ccab958065881dfcc2a4bcbe0104517139c2e7391fa"
FRACTIONS=((0.,)*5,(.5,)*5,(1.,)*5,(0.,.25,.5,.75,1.))
VECTORS=INPUTS[:-1]
RAILS=(12.,15.)
LOADS=(10000.,100000.)
FREQS=(20.,100.,1000.,10000.,20000.,40000.,60000.)

def translated(f,rail,load,x,model74,model72):
    rs=1000.
    raw=deck(f,rs,load,x)
    lines=[".netlist",f"Vplus vp 0 {rail}",f"Vminus vn 0 {-rail}"]
    for line in raw[1:-2]:
        if line.startswith("Vstim"):
            a=line.split();lines.append(" ".join(a[:3]+["AC",a[3]]))
        elif line.startswith("Ecell"):
            i=int(line.split()[0][5:]);d="TL074" if i<4 else "TL072"
            lines.append(f"Xcell{i} wiper{i} minus{i} vp vn cell{i} {d}")
        elif line.startswith("Esum"):
            lines.append("Xsummer 0 bus vp vn sum TL072")
        else:lines.append(line)
    return "\n".join(lines+model74.strip().splitlines()+model72.strip().splitlines()+[".end",""])

def measure(tl074,tl072):
    raw=(ROOT/"database/source-revision-audits/bmc049-mixer-dc-691.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Exact visible DC receipt differs")
    m74=translate_linear_poly(model_bytes(tl074,TL074_SHA))
    m72=translate_linear_poly(model_bytes(tl072,TL072_SHA))
    cond=list(itertools.product(FRACTIONS,RAILS,LOADS,VECTORS))
    variants={str(i):translated(*c,m74,m72) for i,c in enumerate(cond)}
    if any(v.count("Xcell")!=5 or "Xsummer 0 bus vp vn sum TL072" not in v for v in variants.values()):
        raise ValueError("Missing actual candidate stages")
    results=ac_responses(variants,FREQS,probes=PROBES)
    rows=[]
    for i,(f,rail,load,x) in enumerate(cond):
        want=list(map(complex,reference(f,1000.,load,x)))
        for hz,actual in zip(FREQS,results[str(i)]):
            checks=[compare(a,b) for a,b in zip(actual,want)]
            rows.append({"electrical_fractions":f,"rail_V":rail,"hypothetical_load_ohm":load,"input_vector_V_per_V":x,
                         "frequency_Hz":hz,"measured_complex":[[v.real,v.imag] for v in actual],
                         "ideal_complex":[[v.real,v.imag] for v in want],"checks":checks,"pass":all(c["pass"] for c in checks)})
    return {"scope":"BMC049_visible_five_cell_TL074_TL072_family_conditional_AC","prior_receipt_sha256":PRIOR,
            "manufacturer_model_sha256":{"TL074":TL074_SHA,"TL072":TL072_SHA},
            "hypothetical_source_resistance_ohm":1000,"limits":{"db":.1,"phase_deg":2.,"null_V_per_V":.001},
            "probes":PROBES,"cases":len(rows),"passes":sum(r["pass"] for r in rows),
            "observation_passes":sum(c["pass"] for r in rows for c in r["checks"]),
            "null_observations":sum(c["null_error"] is not None for r in rows for c in r["checks"]),
            "null_passes":sum(c["null_error"] is not None and c["pass"] for r in rows for c in r["checks"]),
            "rows":rows,"actual_device_grade_supply_network_and_pot_orientation_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tl074",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.tl074,a.tl072),sort_keys=True,separators=(",",":"),allow_nan=False))
