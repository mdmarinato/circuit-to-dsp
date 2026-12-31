"""Pinned original Len Popp Wavefolder V2 source and numbered PCB review.

A matched partition is not evidence of copper continuity, intended labels,
bus electrical behavior, or a playable device. Preserve every mismatch.
"""
import argparse
from hashlib import sha1,sha256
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
from scripts.check_len_mixer1_intake import native_annotation,anonymous_pads,review_xml,REVISION
from circuit2vult.kicad import inspect_kicad_xml
from scripts.check_len_mixer2_intake import pinless_inventory

HASHES={"Wavefolder.kicad_sch":"acf4e83332b9876e119ebfc520d006cc06a30022349256e834cad8c3c3dba8cc",
        "Wavefolder.kicad_pcb":"7d354fd4662dae915ce54fa84446a5e2cebb66a83f70adea14a0eb4cbdd696ad",
        "Wavefolder.kicad_pro":"41208c5fc8fb36375542bfaa61aa42fc3ba1c87cb0e66083c9bec122a539e97e",
        "README.md":"29981d1abca45deee72673a9c9281aa1d69e29d5ce5ee0fa6947bec0af9322b8"}

GIT_HASHES={"README.md":"e4b8ed425683ed6f937555502c6a5a888d0894c6","Wavefolder.kicad_sch":"605726ebbd642a2594c4460a7e26921bc2ea8fe3","Wavefolder.kicad_pcb":"f3d0f1ff43abac21e995033803f9b9addd85423e","Wavefolder.kicad_pro":"3748ff3379153c84dcca4b1e33e238d2ecabd609"}

def pinned(directory):
    out={}
    for name,expected in HASHES.items():
        p=Path(directory)/name
        if p.is_symlink() or not p.is_file():raise ValueError("Missing pinned original: "+name)
        data=p.read_bytes()
        if sha256(data).hexdigest()!=expected or sha1(f"blob {len(data)}\0".encode()+data).hexdigest()!=GIT_HASHES[name]:raise ValueError("Pinned original byte identity differs: "+name)
        out[name]=data
    if b"Creative Commons Attribution 4.0 International License" not in out["README.md"]:
        raise ValueError("Reviewed author license absent.")
    return out


def measure(directory):
    files=pinned(directory);native=files["Wavefolder.kicad_sch"];board=files["Wavefolder.kicad_pcb"]
    closure=verify_hierarchy_dependencies({"Wavefolder.kicad_sch":native},"Wavefolder.kicad_sch")
    with TemporaryDirectory() as tmp:
        p=Path(tmp)
        for name,data in files.items():
            if name!="README.md":(p/name).write_bytes(data)
        env=dict(os.environ)
        for key in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            q=p/key;q.mkdir();env[key]=str(q)
        cmd=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o","fresh.xml","Wavefolder.kicad_sch"],
                           cwd=p,env=env,capture_output=True,check=True,timeout=60)
        if any((p/name).read_bytes()!=data for name,data in files.items() if name!="README.md"):
            raise ValueError("CAD altered original source snapshot.")
        xml=(p/"fresh.xml").read_bytes()
    try:
        strict={"status":"observed","coverage":inspect_kicad_xml(xml)}
    except ValueError as e:strict={"status":"refused","reason":str(e)}
    try:pair={"status":"observed","result":compare_schematic_pcb(xml,board)}
    except ValueError as e:pair={"status":"refused","reason":str(e)}
    return {"scope":"pinned_original_wavefolder_v2_native_and_declared_pads_only","source_revision":REVISION,
            "source_sha256":HASHES,"source_git_blob_sha1":GIT_HASHES,"native_dependencies":closure,"annotation":native_annotation(native),
            "cad_export_diagnostic":(cmd.stdout+cmd.stderr).decode(errors="replace").strip(),
            "review_XML_sha256":sha256(xml).hexdigest(),"review_XML":review_xml(xml),
            "anonymous_board_pads":anonymous_pads(board),"strict_board":pair,"strict_schematic":strict,"pinless_components":pinless_inventory(xml),
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))
