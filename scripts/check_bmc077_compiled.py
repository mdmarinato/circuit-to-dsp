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
        hosts = {"js": json.loads(trace)}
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
