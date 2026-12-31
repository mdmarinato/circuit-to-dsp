"""Pinned Audiout native hierarchy source intake without guessed connectivity."""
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
from scripts.check_len_mixer1_intake import anonymous_pads,review_xml,REVISION
from scripts.check_len_mixer2_intake import pinless_inventory

HASHES={"Audiout.kicad_sch":"5c843d20f730b7c98d44407ca9d932149042f52dd38d7cf61064b2c6871cc878",
        "PanelPower.kicad_sch":"90a5f808e4c9a2f7f2dc0590a8a247b28e335d0f442951ad6b7f312a972dea66",
        "Audiout.kicad_pcb":"b71b63a3e4d5e6865409f5d456964bfeec818c7697f4cb8ea516b9b4ed999765",
        "Audiout.kicad_pro":"b4c5120ac94f1716a579c54d83e592896aed8573042f36a91ecd8367433f501b",
        "README.md":"af605c23fd1ed7cae61ba5cf7753936cb2a0da513e91f640e4e02c515427c044"}


def pinned(directory):
    files={}
    for name,digest in HASHES.items():
        p=Path(directory)/name
        if p.is_symlink() or not p.is_file():raise ValueError("Missing pinned source: "+name)
        data=p.read_bytes()
        if sha256(data).hexdigest()!=digest:raise ValueError("Pinned source byte identity differs: "+name)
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
        proc=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o","fresh.xml","Audiout.kicad_sch"],
                            cwd=p,env=env,capture_output=True,check=True,timeout=60)
        if any((p/n).read_bytes()!=v for n,v in sources.items()):raise ValueError("CAD modified original source.")
        return (p/"fresh.xml").read_bytes(),(proc.stdout+proc.stderr).decode(errors="replace").strip()


def measure(directory):
    files=pinned(directory);schematics={n:b for n,b in files.items() if n.endswith(".kicad_sch")}
    closure=verify_hierarchy_dependencies(schematics,"Audiout.kicad_sch")
    xml,diagnostic=export_xml(files)
    try:
        _,coverage=inspect_hierarchy_with_coverage(xml)
        strict={"status":"observed","coverage":coverage}
    except ValueError as e:strict={"status":"refused","reason":str(e)}
    try:board={"status":"observed","result":compare_schematic_pcb(xml,files["Audiout.kicad_pcb"])}
    except ValueError as e:board={"status":"refused","reason":str(e)}
    return {"scope":"pinned_original_audiout_hierarchy_intake_not_certified","source_revision":REVISION,
            "source_sha256":HASHES,"native_dependencies":closure,"cad_export_diagnostic":diagnostic,
            "review_XML_sha256":sha256(xml).hexdigest(),"literal_unique_contact_inventory":review_xml(xml),
            "pinless_components":pinless_inventory(xml),"strict_schematic":strict,"strict_board":board,
            "anonymous_board_pads":anonymous_pads(files["Audiout.kicad_pcb"]),
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))
