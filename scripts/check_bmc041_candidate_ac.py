"""Candidate TL074/TL072 original visible grouping, forced internal rails, small-signal AC."""
import argparse
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_bmc041_four_outputs import deck,reference,LOAD_CASES
from scripts.check_bmc047_tl074_boundary import compare
from scripts.check_len_adder_signal_reference import model_bytes,TL072_SHA,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
PRIOR="2df29baa18a9ed7d49adc39713799467ba447b0d2549d78f7ac059a4250be6d9"
FRACTIONS=((0.,0.),(.1,.5),(.25,.25))
DRIVES=((1.,0.),(0.,1.),(1.,-1.))
FREQS=(20,100,1000,10000,20000,40000,60000)
PROBES=("suminv","s1","s2","mainbuf","outp1","outp2","outm1","outm2")

def candidate(rail,f,load,drive,models):
    rs,loads=load
    raw=deck(rail,f,(0.,0.),rs,loads)
    lines=[".netlist",f"Vp rail 0 DC {rail}",f"Vn vn 0 DC {-rail}"]
    for line in raw[2:-2]:
        a=line.split()
        if a[0] in ("Vcv","Vmain"):
            v=drive[1 if a[0]=="Vcv"else 0]
            lines.append(" ".join(a[:3]+["DC","0","AC",str(abs(v)),str(180 if v<0 else 0)]))
        elif a[0].startswith("E"):
            name,out,ground,pos,neg,gain=a
            if ground!="0":raise ValueError("Unexpected VCVS ground")
            device="TL072"if name.startswith("Eminusout")else"TL074"
            lines.append(f"X{name[1:]} {pos} {neg} rail vn {out} {device}")
        else:lines.append(line)
    if sum(x.startswith("X")and x.endswith("TL074")for x in lines)!=8 or sum(x.startswith("X")and x.endswith("TL072")for x in lines)!=2:
        raise ValueError("Visible signal group count differs")
    return "\n".join([*lines,*models["TL074"].strip().splitlines(),*models["TL072"].strip().splitlines(),".end",""])

def ideal(f,load,drive):
    rs,loads=load;v,_=reference(0.,f,drive,rs,loads)
    return [complex(x)for x in v[2:6]+v[-4:]]

def measure(directory):
    raw=(ROOT/"database/source-revision-audits/bmc041-visible-connectivity-791.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Visible signal groups differ")
    models={name:translate_linear_poly(model_bytes(directory/f"{name}.301",sha))for name,sha in (("TL074",TL074_SHA),("TL072",TL072_SHA))}
    configs=list(itertools.product((12.,15.),FRACTIONS,LOAD_CASES,DRIVES))
    values=ac_responses({str(i):candidate(*r,models)for i,r in enumerate(configs)},FREQS,probes=PROBES)
    rows=[]
    for i,(rail,f,load,drive) in enumerate(configs):
        w=ideal(f,load,drive)
        for hz,a in zip(FREQS,values[str(i)]):
            checks=[compare(x,y)for x,y in zip(a,w)]
            rows.append({"rail_v":rail,"electrical_fractions":f,"main_source_ohm":load[0],"receiver_loads_ohm":load[1],
                         "AC_input_vector":drive,"frequency_hz":hz,"actual":[[v.real,v.imag]for v in a],
                         "ideal":[[v.real,v.imag]for v in w],"checks":checks,"pass":all(c["pass"]for c in checks)})
    return {"scope":"BMC041_visible_eight_TL074_two_TL072_section_translated_candidate_AC",
            "source_review_sha256":PRIOR,"model_sha256":{"TL074":TL074_SHA,"TL072":TL072_SHA},
            "nominal_rail_v":15,"12v_extrapolation_diagnostic":True,"native_POLY_engine_qualified":False,
            "limits":{"db":.1,"phase_deg":2.,"null_v_per_v":.001},"probes":PROBES,"rows":rows,
            "passes":sum(r["pass"]for r in rows),"observation_passes":sum(c["pass"]for r in rows for c in r["checks"]),
            "null_observations":sum(c["null_error"]is not None for r in rows for c in r["checks"]),
            "null_passes":sum(c["null_error"]is not None and c["pass"]for r in rows for c in r["checks"]),
            "actual_device_taper_and_supply_network_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
