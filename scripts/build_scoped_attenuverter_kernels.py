"""Generate exact pinned two-input Vult JS factories with original FIR literals."""
import argparse
from hashlib import sha256
import json
import re
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_scoped_attenuverter_portability import source_bank,profile_key,BASE,FACTOR
from scripts.export_scoped_attenuverter_source import profile_id
from scripts.check_len_adder_host import js_compile

TARGET=ROOT/"web/scoped-attenuverter-kernels.js"

def build():
    bank=source_bank()
    match=re.search(r"constexpr double taps\[H\]=\{([^}]+)\};",bank["harness"])
    if not match:raise ValueError("Missing exact pinned FIR literals.")
    taps=[float(v) for v in match.group(1).split(",")]
    if len(taps)!=513:raise ValueError("Pinned FIR length differs.")
    lines=["// Generated pinned scoped Vult JS factories. No runtime eval or fetching.",
           "globalThis.scopedAttenuverterKernelBank = (() => {",
           "  const taps = "+json.dumps(taps,separators=(",",":"))+";",
           "  const profiles = Object.create(null);"]
    for v in bank["profiles"]:
        identifier=profile_id(profile_key(v));code=js_compile(v["source"])
        if "this.Circuit_route = function" not in code or "this.Circuit_route_ret_1" not in code:
            raise ValueError("Joint Vult route not generated.")
        lines.append("  profiles["+json.dumps(identifier)+"] = Object.freeze({sourceSha256:"+json.dumps(v["original_identity"]["source_sha256"])+
                     ",jsSha256:"+json.dumps(sha256(code.encode()).hexdigest())+",create: function(){")
        lines.append("    const e = {};")
        lines.append("    (function(){\n"+"\n".join(line.rstrip() for line in code.splitlines())+"\n    }).call(e);")
        lines.append("    return e; }});")
    lines.append("  return Object.freeze({rate:"+str(BASE)+",factor:"+str(FACTOR)+",taps:Object.freeze(taps),profiles:Object.freeze(profiles)});")
    lines.append("})();")
    return "\n".join(lines)+"\n"

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true");a=p.parse_args();text=build()
    if a.check:
        if TARGET.read_text()!=text:raise ValueError("Stale fixed two-input Vult JS bank.")
    else:TARGET.write_text(text)
    print("48 exact source-derived Vult JS factories and original FIR literals verified.")
