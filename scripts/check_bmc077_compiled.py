"""Offline Vult checks for settled, forced binary inputs only."""
import json
import subprocess
from hashlib import sha256
from tempfile import TemporaryDirectory
from pathlib import Path

from scripts.check_bmc077_ladder_codes import bits, ROOT
from scripts.check_bmc077_calibration import LIMIT

SOURCE = """fun route(a:real,b:real,c:real,d:real,e:real,f:real) {
  val word = 32.0*a+16.0*b+8.0*c+4.0*d+2.0*e+f;
  return (word*0.078125,word/12.0,word*0.0834);
}
fun process(x:real):real { val (a,b,c)=route(x,0.0,0.0,0.0,0.0,0.0); return a; }
fun noteOn(note:int,velocity:int,channel:int) {}
fun noteOff(note:int,channel:int) {}
fun controlChange(control:int,value:int,channel:int) {}
"""
JS = """
const {code,frames}=JSON.parse(require('fs').readFileSync(0,'utf8'));
const api={};
new Function(code).call(api);
function trace(){
  const c=api.Circuit_route_init();
  return frames.map(frame=>{
    api.Circuit_route(c,...frame);
    return [0,1,2].map(i=>api['Circuit_route_ret_'+i](c));
  });
}
const a=JSON.stringify(trace());
if(a!==JSON.stringify(trace()))throw Error("reset");
process.stdout.write(a);
"""


HOST = r"""
#include "circuit.h"
#include <iostream>
#include <iomanip>
int main() {
    Circuit_route_type c;
    Circuit_route_init(c);
    float x[WIDTH];
    while (std::cin >> x[0]) {
        for (int i=1; i<WIDTH; ++i) if (!(std::cin >> x[i])) return 2;
        for (float b:x) if (b != 0 && b != 1) return 2;
        Circuit_route(c, ARGS);
        std::cout << std::setprecision(17) << Circuit_route_ret_0(c) << ' '
                  << Circuit_route_ret_1(c) << ' ' << Circuit_route_ret_2(c) << '\n';
    }
    return std::cin.eof() ? 0 : 2;
}
"""


def run_native(compiler, path, frames, width):
    args = ", ".join(f"x[{i}]" for i in range(width))
    (path/"host.cpp").write_text(HOST.replace("WIDTH", str(width)).replace("ARGS", args))
    subprocess.run([compiler, "-ccode", "-o", "circuit", "Circuit.vult"], cwd=path, check=True, timeout=30)
    subprocess.run(["c++", "-O2", "-std=c++17", "-ffp-contract=off", "-I", ROOT/"plugins",
                    "circuit.cpp", "host.cpp", "-o", "host"], cwd=path, check=True, timeout=30)
    payload = "".join(" ".join(map(str, row))+"\n" for row in frames)
    def trace():
        return subprocess.check_output([path/"host"], input=payload, text=True, timeout=30)
    result = trace()
    if result != trace():
        raise ValueError("Native reset differs")
    return [list(map(float, line.split())) for line in result.splitlines()]


def render(source, frames, width):
    if not frames or any(len(row) != width or any(type(b) is not int or b not in (0, 1)
                                                 for b in row) for row in frames):
        raise ValueError("Expected complete binary words")
    compiler = ROOT / "node_modules/.bin/vultc"
    with TemporaryDirectory() as td:
        path = Path(td)
        (path/"Circuit.vult").write_text(source)
        js = subprocess.check_output([compiler, "-jscode", "Circuit.vult"], cwd=td, text=True, timeout=30)
        trace = subprocess.check_output(["node", "-e", JS], cwd=td, text=True, timeout=30,
                                        input=json.dumps({"code": js, "frames": frames}))
        hosts = {"js": json.loads(trace), "native": run_native(compiler, path, frames, width)}
        if any(len(rows) != len(frames) or any(len(r) != 3 for r in rows) for rows in hosts.values()):
            raise ValueError("Truncated host output")
        return hosts


def compare(words):
    hosts = render(SOURCE, [bits(i) for i in words], 6)
    rows = {}
    for host, values in hosts.items():
        rows[host] = []
        for k, lsb in enumerate((5/64, 1/12, .0834)):
            errors = [abs(row[k]-word*lsb) for word, row in zip(words, values, strict=True)]
            rows[host].append({"lsb_v": lsb, "peak_v": max(errors),
                               "refused": [i for i, e in enumerate(errors) if not e <= LIMIT]})
    return rows


def measure():
    import struct
    from fractions import Fraction
    result = compare(range(64))
    for row, target in zip(result["native"], (Fraction(5, 64), Fraction(1, 12), Fraction(417, 5000)), strict=True):
        floor = []
        for i in range(64):
            nearest, = struct.unpack("f", struct.pack("f", float(target*i)))
            if abs(nearest-target*i) > LIMIT:
                floor.append(i)
        if not set(floor) <= set(row["refused"]):
            raise ValueError("Inconsistent native precision")
        row["nearest_float32_also_refused"] = floor
    return {"source_sha256": sha256(SOURCE.encode()).hexdigest(),
            "scope": "settled binary words, no timing or device model", "limit_v": LIMIT,
            "hosts": result, "plugin_verified": False, "whole_circuit_DSP_qualified": False}


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2, allow_nan=False))
