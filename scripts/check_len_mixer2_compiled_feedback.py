"""Actual compiled C++ widened joint state and scalar output feedback."""

import argparse
from hashlib import sha256
import itertools
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_len_mixer2_nominal_discrete import qualified_candidates, FREQS, RATE, N
from scripts.check_len_mixer2_discrete import joint_source, verdict
from scripts.check_len_mixer2_native_precision import capture, widen, COMPILER
from scripts.check_len_mixer2_output_floor import WIDE
from scripts.check_len_mixer2_output_feedback import feedback
from scripts.check_len_mixer2_vendor_open import vendor_deck, source_review, model_bytes, TL074_SHA, translate_linear_poly, ac_responses, FRACTIONS

HOST = '''#include <iostream>
#include <iomanip>
#include "circuit.h"
struct OutputFeedback {
    double residual = 0.;
    float sample(double value) {
        const double adjusted = value + residual;
        const float output = static_cast<float>(adjusted);
        residual = adjusted - static_cast<double>(output);
        return output;
    }
};
int main(int argc,char** argv){
    int n=std::stoi(argv[1]);
    for(int side=0;side<6;side++){
        Circuit_route_type c;Circuit_route_init(c);
        OutputFeedback o1,o2;
        for(int i=0;i<n;i++){
            Circuit_route(c,''' + ",".join(f"(i==0&&side=={j})?1.:0." for j in range(6)) + ''');
            const double x=Circuit_route_ret_0(c),y=Circuit_route_ret_1(c);
            const float a=o1.sample(x),b=o2.sample(y);
            std::cout<<std::hexfloat<<x<<" "<<y<<" "<<a<<" "<<b<<" "<<o1.residual<<" "<<o2.residual<<"\\n";
        }
    }
}
'''


def compiled_capture(source, n=N):
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work/"Circuit.vult").write_text(source)
        subprocess.run([COMPILER,"-ccode","-o","circuit","Circuit.vult"],
                       cwd=work,check=True,capture_output=True,timeout=30)
        names=("circuit.cpp","circuit.h","circuit.tables.h")
        raw={name:(work/name).read_text() for name in names}
        if "vultin_" in raw["circuit.cpp"] or "float " not in raw["circuit.h"]:
            raise ValueError("Unexpected generated scalar implementation.")
        (work/"host.cpp").write_text(HOST)
        results, hashes = {}, {}
        for name in WIDE:
            generated={k:widen(v,name=="wide_float_literals") for k,v in raw.items()}
            for key,value in generated.items():
                (work/key).write_text(value)
            hashes[name]={k:sha256(v.encode()).hexdigest() for k,v in generated.items()}
            subprocess.run([shutil.which("c++"),"-O2","-std=c++17","-ffp-contract=off",
                            "-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],
                           cwd=work,check=True,capture_output=True,timeout=30)
            payload=subprocess.check_output([work/"host",str(n)],timeout=30)
            if payload!=subprocess.check_output([work/"host",str(n)],timeout=30):
                raise ValueError("Compiled feedback reset mismatch.")
            trace=np.asarray([[float.fromhex(v) for v in line.split()] for line in payload.decode().splitlines()]).reshape(6,n,6)
            if not np.isfinite(trace).all():
                raise ValueError("Non-finite compiled output.")
            if not np.array_equal(trace[:,:,2:4],trace[:,:,2:4].astype(np.float32).astype(float)):
                raise ValueError("Feedback capture is not exact binary32.")
            results[name]=(trace[:,:,:2],trace[:,:,2:4],trace[:,:,4:])
        return results,hashes


def measure(directory, model_path):
    if source_review(directory)["coverage"]["observed_contact_count"] != 226:
        raise ValueError("Original source topology differs.")
    fits=qualified_candidates()
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    cases=list(itertools.product((12,15),FRACTIONS,(False,True)))
    actual=ac_responses({f"{i}-{drv}":vendor_deck(model,(True,)*6,patched,q,drv,rail)
                         for i,(rail,q,patched) in enumerate(cases) for drv in range(6)},FREQS,probes=("out1","out2"))
    angle=np.exp(-2j*np.pi*np.outer(np.asarray(FREQS)/RATE,np.arange(N)))
    rows,hosts=[],[]
    for i,(rail,q,patched) in enumerate(cases):
        src=joint_source(fits,rail,q,patched,RATE)
        original,_=capture(src,variants=WIDE)
        compiled,hashes=compiled_capture(src)
        common={"rail_v":rail,"pot_resistance_fractions":q,"output1_patched":patched}
        identical={}
        for name,(wide,out,residual) in compiled.items():
            expected,expected_residual=feedback(original[name])
            identical[name]={"wide_exact":bool(np.array_equal(wide,original[name])),
                             "scalar_exact":bool(np.array_equal(out,expected)),
                             "residual_exact":bool(np.array_equal(residual,expected_residual))}
        hosts.append({**common,"source_sha256":sha256(src.encode()).hexdigest(),
                      "generated_sha256":hashes,
                      "host_sha256":sha256(HOST.encode()).hexdigest(),"identical":identical})
        for drv in range(6):
            target=np.asarray(actual[f"{i}-{drv}"])
            for j,port in enumerate(("out1","out2")):
                active=(rail,q,patched,drv,port) in fits
                for k,hz in enumerate(FREQS):
                    row={**common,"driver":drv,"port":port,"active":active,"hz":hz}
                    for name,(_,out,_) in compiled.items():
                        row[name]=verdict(angle[k]@out[drv,:,j],target[k,j],active)
                    rows.append(row)
    return {"scope":"actual_compiled_widened_joint_state_output_feedback_open_detector",
            "rate":RATE,"frequency_hz":FREQS,"impulse_samples":N,"transport":"exact_hexadecimal",
            "refit":False,"hosts":hosts,"observations":rows,"oversampled_host_qualified":False,
            "actual_detector_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
