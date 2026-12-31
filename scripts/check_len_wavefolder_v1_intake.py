"""Pinned original Len Popp Wavefolder V1 source and numbered PCB review.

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

HASHES={
    "README.md": "f7da3685b8bd9252014d8e136e935f6d1a1efdbce9119bf7f0d7ceff0aefee65",
    "Wavefolder-BOM.csv": "dbf0b1a29b5a12f8afe2bb9f2d5c1cb60d0d4e6d70519c2d8ce4f357406d426a",
    "Wavefolder.kicad_pcb": "8f5813da612cbcdcaa004dd3b1877709a3c2b6fb186aeca3f06a1c58c332290b",
    "Wavefolder.kicad_pro": "b28515e3c08950ccf40dd9b648db84488cce82a0b860f8782a609f7fc1a4eba4",
    "Wavefolder.kicad_sch": "6a90f05f6581ebb048c7dcf5e700b8c0ed4d14274867659c6c9d469601db4399",
    "layout-guide.pdf": "34fc3f0df0ebc78786dcb93b3841fcb2a3ef3e1c5f65db610be43fa1abdd51ad",
    "schematic.pdf": "e05e40c9bb48a011e382477e55a2cadfb3ee48af2b7c844f4c907e1f2a487f19"
}
GIT_HASHES={
    "README.md": "d489d19d9d0eb45c564ccf05be450424a1c0b8d3",
    "Wavefolder-BOM.csv": "184b80377c2310df314aaf5c4f7e89125b1690ff",
    "Wavefolder.kicad_pcb": "34873ebab407f9608c8f2acffc739df12b1130af",
    "Wavefolder.kicad_pro": "1d6c02316c93b843aed44c897f908b4beef43ea4",
    "Wavefolder.kicad_sch": "c46928134b5f2b67b49f88f65f0ad58ca260d82b",
    "layout-guide.pdf": "eb78a7da3e84d96f4843c310485bb548ee3eb22f",
    "schematic.pdf": "e137c64d627841b96d7ea4789016afa452862c6b"
}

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
    notes=files["README.md"]
    if b"Two separate wavefolding channels"not in notes or b"Channel 1 output is normalled"not in notes or b"just a guide showing how I placed"not in notes:
        raise ValueError("Original historical design or placement guide boundary differs")
    return {"scope":"pinned_original_wavefolder_v1_native_and_declared_pads_only","source_revision":REVISION,
            "source_sha256":HASHES,"source_git_blob_sha1":GIT_HASHES,"native_dependencies":closure,"annotation":native_annotation(native),
            "cad_export_diagnostic":(cmd.stdout+cmd.stderr).decode(errors="replace").strip(),
            "review_XML_sha256":sha256(xml).hexdigest(),"review_XML":review_xml(xml),
            "anonymous_board_pads":anonymous_pads(board),"strict_board":pair,"strict_schematic":strict,"pinless_components":pinless_inventory(xml),
            "historical_V1_distinct_from_V2":True,"author_two_channel_normalled_design":True,"author_external_placement_guide_only":True,
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))
