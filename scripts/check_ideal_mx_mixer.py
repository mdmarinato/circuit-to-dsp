"""Compile original ideal ten-cell Vult and exercise JS/native against separate oracle."""
import json
import random
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.ideal_mx_mixer import PROFILE_ID, VULT_SOURCE, validate_frame
from scripts.check_bmc049_mx_expansion import reference, FRACTIONS

PRIOR = "a434bddd13567a2827a59de918cf086900c8ef0f07dfb8e7121b17680c75f1c0"
V_LIMIT = 2e-6
I_LIMIT = 1e-10

JS = r"""
const {js,x}=JSON.parse(require('fs').readFileSync(0,'utf8')),api={};new Function(js).call(api);
function run(parts){const c=api.Circuit_route_init(),out=[];let i=0;
 for(const n of parts)for(let j=0;j<n;j++){
  const f=x[i++];if(!Array.isArray(f)||f.length!==20||!f.every(Number.isFinite)||f.slice(0,10).some(v=>Math.abs(v)>.1)||f.slice(10).some(v=>v<0||v>1))throw Error('scope');
  api.Circuit_route(c,...f);out.push(Array.from({length:12},(_,k)=>api['Circuit_route_ret_'+k](c)));
 }if(i!==x.length)throw Error('partition');return out;}
const a=run([x.length]);if(JSON.stringify(a)!==JSON.stringify(run([1,127,x.length-128]))||JSON.stringify(a)!==JSON.stringify(run([x.length])))throw Error('repeat');
console.log(JSON.stringify(a));
"""
CPP = r"""
#include <iostream>
#include <iomanip>
#include <cmath>
#include "circuit.h"
int main(){
 Circuit_route_type c;Circuit_route_init(c);float v[20];
 while(std::cin>>v[0]){
  for(int k=1;k<20;k++)if(!(std::cin>>v[k]))return 2;
  for(int k=0;k<20;k++)if(!std::isfinite(v[k])||(k<10?std::fabs(v[k])>.1f:v[k]<0||v[k]>1))return 2;
  Circuit_route(c,ARGS);
  std::cout<<std::setprecision(9)<<RETURNS<<"\n";
 }return std::cin.eof()?0:2;
}
""".replace("ARGS", ",".join(f"v[{i}]" for i in range(20))).replace(
    "RETURNS", '<<" "<<'.join(f"Circuit_route_ret_{i}(c)" for i in range(12)))


def fixtures():
    rows = [[*(.1 if i == j else 0. for i in range(10)), *f]
            for f in FRACTIONS for j in range(10)]
    # Opposite sign across separate board groups, plus all-center and silence.
    rows += [[.1, *([0.] * 4), -.1, *([0.] * 4), *([1.] * 10)],
             [*([.1] * 10), *([.5] * 10)], [0.] * 20]
    rng = random.Random(705)
    rows += [[*(rng.uniform(-.1, .1) for _ in range(10)), *(rng.random() for _ in range(10))]
             for _ in range(1024)]
    return [validate_frame(row) for row in rows]


def render(frames):
    x = [validate_frame(row) for row in frames]
    compiler = ROOT / "node_modules/.bin/vultc"
    with tempfile.TemporaryDirectory() as temp:
        p = Path(temp)
        (p / "Circuit.vult").write_text(VULT_SOURCE)
        js = subprocess.check_output([compiler, "-jscode", p / "Circuit.vult"], text=True, timeout=30)
        j = np.asarray(json.loads(subprocess.check_output(["node", "-e", JS],
                            input=json.dumps({"js": js, "x": x}).encode(), timeout=30)))
        subprocess.run([compiler, "-ccode", "-o", "circuit", "Circuit.vult"], cwd=p,
                       check=True, capture_output=True, timeout=30)
        (p / "host.cpp").write_text(CPP)
        subprocess.run(["c++", "-O2", "-std=c++17", "-ffp-contract=off", "-I",
                        str(ROOT / "plugins"), "circuit.cpp", "host.cpp", "-o", "host"],
                       cwd=p, check=True, capture_output=True, timeout=30)
        payload = "".join(" ".join(f"{v:.17g}" for v in row)+"\n" for row in x).encode()
        proc = [p / "host"]
        raw = subprocess.check_output(proc, input=payload, timeout=30)
        if raw != subprocess.check_output(proc, input=payload, timeout=30):
            raise ValueError("Native repeat differs")
        bad = subprocess.run(proc, input=("0 " * 19+"1.1\n").encode(), capture_output=True, timeout=30)
        if bad.returncode != 2 or bad.stdout:
            raise ValueError("Native invalid input escaped")
        c = np.asarray([[float(v) for v in line.split()] for line in raw.decode().splitlines()])
    if j.shape != (len(x), 12) or c.shape != j.shape or not np.isfinite(j).all() or not np.isfinite(c).all():
        raise ValueError("Incomplete host output")
    return j, c


def measure():
    raw = (ROOT / "database/source-revision-audits/bmc049-mx-expansion-704.json").read_bytes()
    if sha256(raw).hexdigest() != PRIOR:
        raise ValueError("Exact expansion reference differs")
    frames = fixtures()
    wanted = []
    for row in frames:
        full = reference(row[10:], 1000., 100000., row[:10])
        wanted.append(full[:10] + full[-2:])
    target = np.asarray(wanted)
    j, c = render(frames)
    defects = {}
    for name, actual in (("JS", j), ("native", c)):
        defects[name] = {"voltage_max_error_v": float(np.max(abs(actual[:,:11]-target[:,:11]))),
                         "mx_current_max_error_a": float(np.max(abs(actual[:,11]-target[:,11])))}
    basis = len(FRACTIONS) * 10
    isolated = all(j[i,k] == c[i,k] == 0 for i in range(basis) for k in range(10) if k != i%10)
    nulls = bool(np.all(j[basis:basis+3,10] == 0) and np.all(c[basis:basis+3,10] == 0))
    passed = isolated and nulls and all(e["voltage_max_error_v"] <= V_LIMIT and e["mx_current_max_error_a"] <= I_LIMIT for e in defects.values())
    return {"scope": "original_generic_ten_input_ten_control_ideal_static_vult",
            "profile_id": PROFILE_ID, "source_sha256": sha256(VULT_SOURCE.encode()).hexdigest(),
            "prior_receipt_sha256": PRIOR, "frames": len(frames), "scalar_comparisons_per_host": int(target.size),
            "voltage_limit_v": V_LIMIT, "mx_current_limit_a": I_LIMIT, "errors": defects,
            "basis_isolation_exact": isolated, "cross_board_center_silence_nulls_exact": nulls,
            "JS_repeat_partition_exact": True, "native_repeat_exact": True, "pass": passed,
            "actual_expansion_hardware_qualified": False, "whole_circuit_DSP_qualified": False,
            "physical_fidelity": "not_run"}


if __name__ == "__main__":
    print(json.dumps(measure(), sort_keys=True, separators=(",", ":"), allow_nan=False))
