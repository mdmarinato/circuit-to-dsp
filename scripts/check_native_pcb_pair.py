"""Audit exact pinned original schematic and PCB logical net assignments."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.native_pcb_pair import compare_schematic_pcb
from circuit2dsp.native_hierarchy_source import verify_hierarchy_dependencies


def check(schematic,pcb,schematic_sha,pcb_sha):
    a,b=Path(schematic).read_bytes(),Path(pcb).read_bytes()
    if sha256(a).hexdigest()!=schematic_sha or sha256(b).hexdigest()!=pcb_sha:
        raise ValueError("Original schematic or PCB hash mismatch.")
    verify_hierarchy_dependencies({"source.kicad_sch":a},"source.kicad_sch")
    with TemporaryDirectory() as tmp:
        p=Path(tmp);(p/"source.kicad_sch").write_bytes(a)
        env=dict(os.environ)
        for key in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            q=p/key;q.mkdir();env[key]=str(q)
        proc=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml",
                             "-o","source.xml","source.kicad_sch"],cwd=p,env=env,capture_output=True,check=True,timeout=60)
        if proc.stdout.strip() or proc.stderr.strip():
            raise ValueError("CAD export emitted messages: review the native schematic.")
        result=compare_schematic_pcb((p/"source.xml").read_bytes(),b)
    result["native_schematic_sha256"]=schematic_sha
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--schematic",type=Path,required=True)
    p.add_argument("--pcb",type=Path,required=True)
    p.add_argument("--schematic-sha256",required=True)
    p.add_argument("--pcb-sha256",required=True)
    a=p.parse_args()
    print(json.dumps(check(a.schematic,a.pcb,a.schematic_sha256,a.pcb_sha256),indent=2))
