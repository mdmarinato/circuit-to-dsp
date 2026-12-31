"""Build exact pinned Vult JS factories and fixed FIR taps for scoped bench."""
import argparse
from hashlib import sha256
import json
import re
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.export_scoped_adder import select,BASE,FACTOR,BOUNDARIES
from scripts.export_scoped_adder_source import profile_id
from scripts.check_len_adder_host import js_compile

TARGET=ROOT/"web/scoped-adder-kernels.js"


def build():
    # The exact original causal harness already pins every FIR literal.
    # Do not regenerate taps with platform-specific NumPy transcendental math.
    _,host,_,_=select(12,BOUNDARIES[0])
    match=re.search(r"constexpr double taps\[H\]=\{([^}]+)\};",host)
    if not match:raise ValueError("Missing pinned FIR literals.")
    exact_taps=[float(v) for v in match.group(1).split(",")]
    if len(exact_taps)!=513:raise ValueError("Pinned FIR population differs.")
    lines=["// Generated pinned scoped Vult JS factories. No runtime eval or fetching.",
           "globalThis.scopedAdderKernelBank = (() => {",
           "  const taps = "+json.dumps(exact_taps,separators=(",",":"))+";",
           "  const profiles = Object.create(null);"]
    for rail in (12,15):
        for b in BOUNDARIES:
            identifier=profile_id(rail,b)
            source,_,identity,_=select(rail,b)
            code=js_compile(source)
            if "this.Circuit_route = function" not in code or "this.Circuit_route_ret_1" not in code:
                raise ValueError("Joint Vult route not generated.")
            lines.append("  profiles["+json.dumps(identifier)+"] = {sourceSha256:"+json.dumps(identity["source_sha256"])+
                         ",jsSha256:"+json.dumps(sha256(code.encode()).hexdigest())+",create: function(){")
            lines.append("    const e = {};")
            lines.append("    (function(){\n"+"\n".join(line.rstrip() for line in code.splitlines())+"\n    }).call(e);")
            lines.append("    return e; }};")
    lines.append("  return Object.freeze({rate:"+str(BASE)+",factor:"+str(FACTOR)+",taps:Object.freeze(taps),profiles:Object.freeze(profiles)});")
    lines.append("})();")
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true")
    args=p.parse_args();text=build()
    if args.check:
        if TARGET.read_text()!=text:raise ValueError("Stale exact scoped Vult JS bank.")
    else:TARGET.write_text(text)
    print("Six exact scoped Vult JS factories and causal FIR taps verified.")
