"""Pinned Filter2 native hierarchy source intake without guessed connectivity."""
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
from circuit2vult.kicad_hierarchy import inspect_hierarchy_with_coverage
from scripts.check_len_mixer1_intake import anonymous_pads,review_xml,REVISION
from scripts.check_len_mixer2_intake import pinless_inventory

HASHES={"Filter2.kicad_sch":"362e34520dbeb2b11d67224afa3e3d0247805c08bf2c299d4ce59daf779a6240",
        "PanelPower.kicad_sch":"3f8ee087c94ef786276d3e14d9caf57f35587491907973ffbf3d8273170c8bff",
        "Filter2.kicad_pcb":"a775265940bd0e2a0083b8d8ea1b74e9a511da3339dbc87fb060139a6a501cf7",
        "Filter2.kicad_pro":"1a355f15719809b8d944bc9a17bbf2dcc0189f1dca151a9790f6664c96c677b2",
        "README.md":"bd5e8dea9b362fd42b29afb3f748214fa22afe85fe2009ee8d19b03a5b5b52bd"}

GIT_HASHES={"README.md":"e231281972dcd5ded11dca5bf28050c33d9ef82f","Filter2.kicad_sch":"66f26eb4f79d3536c0f0c0446ca0cd707f3b870d","PanelPower.kicad_sch":"7f3720db7781ca38f5484d299f519ec380663f16","Filter2.kicad_pcb":"bfd6f318aff0fa91e0c1027baa43f23d87259f27","Filter2.kicad_pro":"82a34c55bb90eb3284bc87aa27c11635d27dd9bd"}

def pinned(directory):
    files={}
    for name,digest in HASHES.items():
        p=Path(directory)/name
        if p.is_symlink() or not p.is_file():raise ValueError("Missing pinned source: "+name)
        data=p.read_bytes()
        if sha256(data).hexdigest()!=digest or sha1(f"blob {len(data)}\0".encode()+data).hexdigest()!=GIT_HASHES[name]:raise ValueError("Pinned source byte identity differs: "+name)
        files[name]=data
    if b"Creative Commons Attribution 4.0 International License" not in files["README.md"]:
        raise ValueError("Author license absent.")
    return files


def export_xml(files):
    sources={n:b for n,b in files.items() if n.endswith(".kicad_sch")}
    with TemporaryDirectory() as tmp:
        p=Path(tmp)
        for n,b in sources.items():(p/n).write_bytes(b)
        env=dict(os.environ)
        for k in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            q=p/k;q.mkdir();env[k]=str(q)
        proc=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o","fresh.xml","Filter2.kicad_sch"],
                            cwd=p,env=env,capture_output=True,check=True,timeout=60)
        if any((p/n).read_bytes()!=v for n,v in sources.items()):raise ValueError("CAD modified original source.")
        return (p/"fresh.xml").read_bytes(),(proc.stdout+proc.stderr).decode(errors="replace").strip()


def measure(directory):
    files=pinned(directory);schematics={n:b for n,b in files.items() if n.endswith(".kicad_sch")}
    closure=verify_hierarchy_dependencies(schematics,"Filter2.kicad_sch")
    xml,diagnostic=export_xml(files)
    try:
        _,coverage=inspect_hierarchy_with_coverage(xml)
        strict={"status":"observed","coverage":coverage}
    except ValueError as e:strict={"status":"refused","reason":str(e)}
    try:board={"status":"observed","result":compare_schematic_pcb(xml,files["Filter2.kicad_pcb"])}
    except ValueError as e:board={"status":"refused","reason":str(e)}
    return {"scope":"pinned_original_filter2_hierarchy_intake_not_certified","source_revision":REVISION,
            "source_sha256":HASHES,"source_git_blob_sha1":GIT_HASHES,"native_dependencies":closure,"cad_export_diagnostic":diagnostic,
            "review_XML_sha256":sha256(xml).hexdigest(),"literal_unique_contact_inventory":review_xml(xml),
            "pinless_components":pinless_inventory(xml),"strict_schematic":strict,"strict_board":board,
            "anonymous_board_pads":anonymous_pads(files["Filter2.kicad_pcb"]),
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))
