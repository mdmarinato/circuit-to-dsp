"""Compare the native KiCad rheostat's actual Studio Vult downloads to ngspice."""

from hashlib import sha256
from http.server import HTTPServer
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import ConverterHandler
from scripts.report_rc_fidelity import errors, within_implementation_limits
from scripts.spice_decks import ac_responses


RATE = 48000
FRAMES = 8192
HZ = np.array([125,500,2000,6000,12000])
MAPPED = RATE / np.pi * np.tan(np.pi * HZ / RATE)
BASIS = np.exp(-2j * np.pi * HZ[:,None] * np.arange(FRAMES) / RATE)


def reference_deck(case, percent):
    # Fixed resistor at the specified electrical fraction; these values
    # are independent of the importer and the downloaded Vult.
    series = 100*percent if case == "series" else 10000
    load = 220*percent if case == "load" else 22000
    return f""".netlist
Rseries in stage {series}
Rsecond stage out 15000
Cstage stage 0 100n
Cout out 0 47n
Rshunt out 0 {load}
.end
"""


def response(file):
    # Vult derives JavaScript names from the source basename. Give the
    # downloaded bytes a valid module name, never altering their contents.
    with TemporaryDirectory() as scratch:
        module=Path(scratch,"Circuit.vult")
        module.write_bytes(file.read_bytes())
        js = subprocess.check_output([ROOT / "node_modules/.bin/vultc", "-jscode", "-samplerate",
                                      str(RATE), module], timeout=30, cwd=ROOT)
    # Measure process(), not filter_sample() with a separately forced setting.
    # This detects a correct runtime control but a mistaken download default.
    out = subprocess.check_output(["node","-e", """
const kernel=require("node:fs").readFileSync(0,"utf8");
const engine={abs:Math.abs,exp:Math.exp};
new Function(kernel).call(engine);
const name=Object.keys(engine).find(x=>x.endsWith("_process"));
const run=engine[name], init=engine[name+"_init"];
if(typeof run!=="function" || typeof init!=="function")throw Error("Missing compiled process.");
const state=init.call(engine);
console.log(JSON.stringify(Array.from({length:8192},(_,i)=>run.call(engine,state,i===0?1:0))));
"""],
                                  input=js, timeout=15)
    impulse = np.asarray(json.loads(out),dtype=float)
    assert impulse.shape == (FRAMES,) and np.isfinite(impulse).all() and abs(impulse[-1])<1e-12
    return BASIS @ impulse, sha256(js).hexdigest()


def verify(folder, reference):
    rows=[]
    for case in ("series","load"):
        computed={}
        for pct in (1,50,100):
            file=folder / f"{case}-{pct}.vult"
            actual,kernel=response(file)
            computed[pct]=actual
            key=f"{case}-{pct}"
            metric=errors(actual,reference[key])
            assert within_implementation_limits(metric),(case,pct,metric)
            rows.append(dict(case=case,percent=pct,file_sha256=sha256(file.read_bytes()).hexdigest(),
                             compiled_sha256=kernel,**metric))
        for pct in (1,50):
            key=f"{case}-{pct}"
            negative=errors(computed[100],reference[key])
            assert not within_implementation_limits(negative),(case,pct,negative)
            rows.append(dict(case=case,percent=pct,negative="fixed 100% caught",**negative))
    return rows


if __name__ == "__main__":
    refs=ac_responses({f"{case}-{pct}":reference_deck(case,pct)
                      for case in ("series","load") for pct in (1,50,100)}, MAPPED)
    with HTTPServer(("127.0.0.1",0),ConverterHandler) as server, TemporaryDirectory() as folder:
        worker=Thread(target=server.serve_forever,daemon=True)
        worker.start()
        try:
            for mount,tag in (("","root"),("/circuit2vult","submount")):
                out=Path(folder,tag)
                out.mkdir()
                subprocess.run(["node", ROOT / "scripts/check_rheostat_browser.cjs",
                                f"http://127.0.0.1:{server.server_port}{mount}/",
                                ROOT / "fixtures/kicad",out],cwd=ROOT,check=True,timeout=100)
                print(json.dumps({"mount":tag,"frequencies_hz":HZ.tolist(),"results":verify(out,refs)},
                                 indent=2, allow_nan=False))
        finally:
            server.shutdown()
