"""Pinned dual Attenuverter original hierarchy review, with board refusal.

The declared 160 unit contacts are represented in CAD XML without warning.
This is a logical review, not a certified whole device or a PCB continuity
claim. Anonymous plated pads remain explicitly outside a numbered net match.
"""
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
from circuit2dsp.native_hierarchy_source import verify_hierarchy_dependencies
from circuit2dsp.native_pcb_pair import compare_schematic_pcb
from circuit2vult.kicad_hierarchy import inspect_hierarchy_with_coverage
from scripts.check_len_mixer1_intake import anonymous_pads,REVISION

HASHES={"Attenuverter.kicad_sch":"ad6dd7ba74a6d26c11cef16fd6b546bcda097471831e09b2ff95f0d723d03b8d",
        "PanelPower.kicad_sch":"57a6043cda8a0fcc64ecf89cc7cd1231e359908287e0a0f2454bc627dd7b4cc7",
        "Attenuverter.kicad_pcb":"85d87426a766ed11b8a1c09a65c8e1e2ba689bc653ff970f50ffa7be26563470",
        "Attenuverter.kicad_pro":"5f2ff072a57c2c1fb0e22a27b57a7433855c10c0213288d7def94264c62cc83f",
        "README.md":"fddb18fed27aa90b03fad10a3dd0687066932ee105d9898593b30b3e16ce1d52"}


def pinned(directory):
    out={}
    for name,expected in HASHES.items():
        p=Path(directory)/name
        if p.is_symlink() or not p.is_file():raise ValueError("Missing pinned original: "+name)
        data=p.read_bytes()
        if sha256(data).hexdigest()!=expected:raise ValueError("Pinned original byte identity differs: "+name)
        out[name]=data
    if b"Creative Commons Attribution 4.0 International License" not in out["README.md"]:
        raise ValueError("Reviewed author license absent.")
    return out


def measure(directory):
    files=pinned(directory)
    schematics={n:b for n,b in files.items() if n.endswith(".kicad_sch")}
    closure=verify_hierarchy_dependencies(schematics,"Attenuverter.kicad_sch")
    with TemporaryDirectory() as tmp:
        p=Path(tmp)
        for n,b in schematics.items():(p/n).write_bytes(b)
        env=dict(os.environ)
        for k in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            q=p/k;q.mkdir();env[k]=str(q)
        cmd=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o","fresh.xml","Attenuverter.kicad_sch"],
                           cwd=p,env=env,capture_output=True,check=True,timeout=60)
        if cmd.stdout.strip() or cmd.stderr.strip():raise ValueError("CAD export emitted messages.")
        if any((p/n).read_bytes()!=b for n,b in schematics.items()):raise ValueError("CAD altered exact original.")
        xml=(p/"fresh.xml").read_bytes()
    _,coverage=inspect_hierarchy_with_coverage(xml)
    if not coverage["all_declared_contacts_represented"]:raise ValueError("Declared contacts missing.")
    board=files["Attenuverter.kicad_pcb"]
    try:compare_schematic_pcb(xml,board)
    except ValueError as e:
        reason=str(e)
        if reason!="Anonymous electrical board pad.":raise
    else:raise ValueError("Original board refusal unexpectedly absent.")
    return {"scope":"pinned_original_dual_attenuverter_hierarchy_review_only","source_revision":REVISION,
            "source_sha256":HASHES,"native_dependencies":closure,"coverage":coverage,
            "cad_export_diagnostic":"","anonymous_board_pads":anonymous_pads(board),
            "board_comparison_refusal":reason,"source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))
