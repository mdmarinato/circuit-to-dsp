"""Selected actual widened arithmetic attribution on frozen balanced Vult code."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_audiout_coherent_discrete import source,candidates,FREQS,PORTS,PROBES,FRACTIONS,FIXTURES,LOADS,expand,loaded,vendor_deck,source_review,model_bytes,TL072_SHA,TL074_SHA,translate_linear_poly
from scripts.check_len_mixer2_native_precision import widen,COMPILER
from scripts.check_len_mixer2_discrete import verdict
from scripts.spice_decks import ac_responses

RATES={48000:262144,384000:1048576}
MODES=("native_float","wide_float_literals","wide_decimal_literals")


def capture(src,n):
    if sys.byteorder!="little":raise ValueError("Require little-endian capture.")
    with TemporaryDirectory() as tmp:
        w=Path(tmp);(w/"Circuit.vult").write_text(src)
        subprocess.run([COMPILER,"-ccode","-o","circuit","Circuit.vult"],cwd=w,check=True,capture_output=True,timeout=30)
        names=("circuit.cpp","circuit.h","circuit.tables.h")
        raw={name:(w/name).read_text() for name in names}
        if "vultin_" in raw["circuit.cpp"] or "float " not in raw["circuit.h"]:
            raise ValueError("Unexpected generated scalar implementation.")
        (w/"host.cpp").write_text('''#include <iostream>
#include "circuit.h"
int main(int argc,char** argv){int n=std::stoi(argv[1]);for(int drv=0;drv<2;drv++){
Circuit_route_type c;Circuit_route_init(c);
for(int i=0;i<n;i++){Circuit_route(c,(i==0&&drv==0)?1.f:0.f,(i==0&&drv==1)?1.f:0.f);
double a[8]={'''+",".join(f"Circuit_route_ret_{j}(c)" for j in range(8))+'''};
std::cout.write(reinterpret_cast<const char*>(a),sizeof(a));}}}
''')
        result,identities={},{}
        for mode in MODES:
            generated=raw if mode=="native_float" else {k:widen(v,mode=="wide_float_literals") for k,v in raw.items()}
            for k,v in generated.items():(w/k).write_text(v)
            identities[mode]={k:sha256(v.encode()).hexdigest() for k,v in generated.items()}
            subprocess.run([shutil.which("c++"),"-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),
                            "circuit.cpp","host.cpp","-o","host"],cwd=w,check=True,capture_output=True,timeout=30)
            payload=subprocess.check_output([w/"host",str(n)],timeout=90)
            if payload!=subprocess.check_output([w/"host",str(n)],timeout=90):raise ValueError("Exact capture reset differs.")
            trace=np.frombuffer(payload,dtype="<f8").reshape(2,n,8)
            if not np.isfinite(trace).all() or (mode=="native_float" and not np.array_equal(trace,trace.astype(np.float32).astype(float))):
                raise ValueError("Invalid actual capture.")
            result[mode]=trace
        return result,identities


def measure(directory,path72,path74):
    if source_review(directory)["coverage"]["observed_contact_count"]!=199:raise ValueError("Original source ledger differs.")
    fits=candidates();m72=translate_linear_poly(model_bytes(path72,TL072_SHA));m74=translate_linear_poly(model_bytes(path74,TL074_SHA))
    q=FRACTIONS[0];rail=12;fixture=FIXTURES[1]
    rows=[];hosts=[]
    for rate,n in RATES.items():
        mapped=[float(rate/np.pi*np.tan(np.pi*f/rate)) for f in FREQS]
        grid=sorted(set(FREQS)|{f for f in mapped if f<=40000})
        actual=ac_responses({str(d):loaded(vendor_deck(m72,m74,(True,True),q,d,LOADS[0],rail),fixture) for d in range(2)},grid,probes=PROBES)
        src=source(fits,rail,q,fixture,rate);traces,ids=capture(src,n)
        hosts.append({"rate":rate,"samples":n,"source_sha256":sha256(src.encode()).hexdigest(),"generated_sha256":ids,
                      "final64_v":{k:float(np.max(abs(v[:,-64:,:]))) for k,v in traces.items()},
                      "final64_common_v":{k:float(np.max(abs(v[:,-64:,[3,7]]))) for k,v in traces.items()}})
        angle=np.exp(-2j*np.pi*np.outer(np.asarray(FREQS)/rate,np.arange(n)))
        for drv in range(2):
            ref=expand(np.asarray(actual[str(drv)]))
            for k,f in enumerate(FREQS):
                if mapped[k]>40000:continue
                for p,port in enumerate(PORTS):
                    row={"rate":rate,"samples":n,"driver":drv,"port":port,"hz":f,"mapped_hz":mapped[k]}
                    target=ref[drv][grid.index(mapped[k]),p]
                    for mode,v in traces.items():row[mode]=verdict(angle[k]@v[drv,:,drv*4+p],target,True)
                    rows.append(row)
    return {"scope":"selected_actual_widened_balanced_line_common_precision_attribution",
            "rail_v":rail,"pot_resistance_fractions":q,"load_fixture_ohm":fixture,"hosts":hosts,"observations":rows,
            "refit":False,"actual_lm4808_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl072",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.tl072,a.tl074),separators=(",",":"),allow_nan=False))
