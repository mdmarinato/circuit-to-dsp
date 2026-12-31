"""Compare all ten ideal terminal voltages with independently wired SPICE."""
import argparse
import itertools
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.harald_710a import audit_source_pdf, ideal_multiple_source
from scripts.spice_decks import ac_responses

COMPILER=ROOT/"node_modules/.bin/vultc"
SOURCE_OHMS=(1000,220)
BASE_LOADS=(100000,47000,22000,1000000,None,150000,68000,None,33000,470000)
INPUTS=np.vstack((np.zeros((1,10)),np.eye(10)*.125,
                  np.array([[.12,-.07,.11,-.03,.05,-.11,.08,.04,-.13,.09],
                            [-.04,.03,-.1,.09,-.07,.06,-.12,.11,.08,-.09]])))
PROBES=tuple(f"p{i}" for i in range(1,11))
FREQS=(20,1000,20000)


def external_loads(drivers):
    return tuple(None if i in drivers else value for i,value in enumerate(BASE_LOADS,1))


def deck(drivers, active):
    """Independent netlist: explicit zero-volt ideal links joining each pin 1."""
    rows=[".netlist",
          f"VA sa 0 AC {int(active==0)}",f"VB sb 0 AC {int(active==1)}",
          f"RSA sa p{drivers[0]} 1000",f"RSB sb p{drivers[1]} 220"]
    # Explicit wire branches, not generated from the DSP expression.
    rows.extend(f"Vwire{i} p{i} ba 0" for i in (1,2,3,4,5))
    rows.extend(f"Vwire{i} p{i} bb 0" for i in (6,7,8,9,10))
    rows.extend(f"RL{i} p{i} 0 {load}" for i,load in enumerate(external_loads(drivers),1) if load is not None)
    return "\n".join([*rows,".end",""])


def js_output(source):
    with TemporaryDirectory() as tmp:
        p=Path(tmp)/"Circuit.vult";p.write_text(source)
        code=subprocess.check_output([COMPILER,"-jscode",p],timeout=30)
        raw=subprocess.check_output(["node","-e",'''
const {src,inputs}=JSON.parse(require('fs').readFileSync(0,'utf8')), e={};
new Function(src).call(e);
function run(){const c=e.Circuit_route_init();
return inputs.map(x=>{e.Circuit_route(c,...x); return Array.from({length:10},(_,i)=>e['Circuit_route_ret_'+i](c));});}
const a=run(); if(JSON.stringify(a)!==JSON.stringify(run())) throw Error('Reset mismatch');
console.log(JSON.stringify(a));
'''],input=json.dumps({"src":code.decode(),"inputs":INPUTS.tolist()}).encode(),timeout=20)
        return np.asarray(json.loads(raw))


def native_output(source):
    with TemporaryDirectory() as tmp:
        p=Path(tmp);(p/"Circuit.vult").write_text(source)
        subprocess.run([COMPILER,"-ccode","-o","circuit","Circuit.vult"],cwd=p,check=True,capture_output=True,timeout=30)
        decl=", ".join(f"x[{i}]" for i in range(10))
        outputs=' << " " << '.join(f"Circuit_route_ret_{i}(c)" for i in range(10))
        (p/"host.cpp").write_text(f'''#include <iostream>
#include <iomanip>
#include "circuit.h"
int main() {{
  Circuit_route_type c; Circuit_route_init(c); float x[10];
  while (std::cin >> x[0]) {{
    for(int i=1;i<10;++i) if(!(std::cin>>x[i]))return 1;
    Circuit_route(c,{decl});
    std::cout << std::setprecision(9) << {outputs} << "\\n";
  }}
}}''')
        subprocess.run([shutil.which("c++"),"-O2","-std=c++17","-ffp-contract=off",
                        "-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],cwd=p,check=True,capture_output=True,timeout=30)
        inputs=("\n".join(" ".join(map(str,x)) for x in INPUTS)+"\n").encode()
        raw=subprocess.check_output([p/"host"],input=inputs,timeout=10)
        if raw!=subprocess.check_output([p/"host"],input=inputs,timeout=10):
            raise ValueError("Native reset mismatch.")
        return np.asarray([[float(v) for v in row.split()] for row in raw.decode().splitlines()])


def measure(pairs):
    variants={f"{a}-{b}-{side}":deck((a,b),side) for a,b in pairs for side in (0,1)}
    references=ac_responses(variants,FREQS,probes=PROBES)
    worst_js=worst_native=worst_ac=0.0
    for a,b in pairs:
        response=np.asarray([references[f"{a}-{b}-{side}"] for side in (0,1)])
        worst_ac=max(worst_ac,float(np.max(np.abs(response[:,1:,:]-response[:,:1,:]))))
        expected=INPUTS[:,[a-1,b-1]]@response[:,1,:].real
        src=ideal_multiple_source((a,b),SOURCE_OHMS,external_loads((a,b)))
        js,native=js_output(src),native_output(src)
        if js.shape!=expected.shape or native.shape!=expected.shape or not np.isfinite(js).all() or not np.isfinite(native).all():
            raise ValueError("Nonfinite or missing callback output.")
        worst_js=max(worst_js,float(np.max(np.abs(js-expected))))
        worst_native=max(worst_native,float(np.max(np.abs(native-expected))))
    if max(worst_js,worst_native,worst_ac)>1e-7:
        raise ValueError("Ideal comparison exceeds the predeclared 1e-7 V bound.")
    # Deliberately reverse the first bus output assignment in compiled JS.
    a,b=pairs[0]
    src=ideal_multiple_source((a,b),SOURCE_OHMS,external_loads((a,b)))
    original=js_output(src)
    mutant=js_output(src.replace("return (a,a,a,a,a,b,b,b,b,b)","return (b,a,a,a,a,b,b,b,b,b)"))
    wrong_route=float(np.max(np.abs(original-mutant)))
    if wrong_route<.01:
        raise ValueError("Wrong-route control was not detected.")
    return {"driver_pairs":len(pairs),"AC_reference_values":len(pairs)*2*len(FREQS)*10,
            "JS_values":len(pairs)*len(INPUTS)*10,"native_values":len(pairs)*len(INPUTS)*10,
            "source_ohms":SOURCE_OHMS,"external_port_loads_before_driver_exclusion":BASE_LOADS,
            "frequencies_hz":FREQS,"tolerance_v":1e-7,"max_JS_error_v":worst_js,
            "max_native_error_v":worst_native,"max_AC_frequency_variation":worst_ac,
            "wrong_route_error_v":wrong_route,"physical_fidelity":"not_run"}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",required=True,type=Path)
    args=parser.parse_args()
    graph=audit_source_pdf(args.source.read_bytes())
    result=measure(list(itertools.product(range(1,6),range(6,11))))
    print(json.dumps({"graph":graph,"ideal_DSP":result},indent=2,allow_nan=False))


if __name__=="__main__":
    main()
