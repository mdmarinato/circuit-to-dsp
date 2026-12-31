"""Pinned Switches native hierarchy source intake without guessed connectivity."""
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

HASHES={'Channels34.kicad_sch': '3aa3e87927dc0bb1f4d979ba67ab1bd6218ba7a830b8653e2fcf8aa10948b2fa', 'PanelPower.kicad_sch': 'c69b67365566e84069895e9da523187fef050d1814f1c9d7d77d9c50274b14d3', 'README.md': '8f705f770e0febfbf271d66e633836de2a2a9ae5d882677ab4fb00b832a445ca', 'Switches.kicad_pcb': '719cd065ff49e7f107bd2eb5a228b65ba0fe109c529f828552d5c1807dca227e', 'Switches.kicad_pro': 'd65a1ba0145fbf6a1a490ba3717ac1b3ea97e42d41db0577194b158f36bb37d6', 'Switches.kicad_sch': 'bda5689cb1fd3acc739f0c7aae78e7a5d9066f02592d88ae17abc10f79b33447'}

GIT_HASHES={'Channels34.kicad_sch': 'a605cc9555654450c0ef989c6351ac36a6c73bf2', 'PanelPower.kicad_sch': '5c148f6094488c4cd6b9510e634ef5ea19f5ccd3', 'README.md': '3adead0640a442f826b063b7c7d9aa9f8863c1c3', 'Switches.kicad_pcb': '365951c3e6d944488213cc8f3b30b70f859d7eef', 'Switches.kicad_pro': 'd7b0abb0de1a9a383542c4e84e8945dd405de3d3', 'Switches.kicad_sch': 'd79fbb7cff40728042524f7beadd1ade7113d5fb'}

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
        proc=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o","fresh.xml","Switches.kicad_sch"],
                            cwd=p,env=env,capture_output=True,check=True,timeout=60)
        if any((p/n).read_bytes()!=v for n,v in sources.items()):raise ValueError("CAD modified original source.")
        return (p/"fresh.xml").read_bytes(),(proc.stdout+proc.stderr).decode(errors="replace").strip()


def measure(directory):
    files=pinned(directory);schematics={n:b for n,b in files.items() if n.endswith(".kicad_sch")}
    closure=verify_hierarchy_dependencies(schematics,"Switches.kicad_sch")
    xml,diagnostic=export_xml(files)
    try:
        _,coverage=inspect_hierarchy_with_coverage(xml)
        strict={"status":"observed","coverage":coverage}
    except ValueError as e:strict={"status":"refused","reason":str(e)}
    try:board={"status":"observed","result":compare_schematic_pcb(xml,files["Switches.kicad_pcb"])}
    except ValueError as e:board={"status":"refused","reason":str(e)}
    return {"scope":"pinned_original_switches_hierarchy_intake_not_certified","source_revision":REVISION,
            "source_sha256":HASHES,"source_git_blob_sha1":GIT_HASHES,"native_dependencies":closure,"cad_export_diagnostic":diagnostic,
            "review_XML_sha256":sha256(xml).hexdigest(),"literal_unique_contact_inventory":review_xml(xml),
            "pinless_components":pinless_inventory(xml),"strict_schematic":strict,"strict_board":board,
            "anonymous_board_pads":anonymous_pads(files["Switches.kicad_pcb"]),
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))
