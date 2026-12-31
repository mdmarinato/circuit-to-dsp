"""Pinned original Mixer2 native hierarchy intake and strict refusal.

Count literal unique contacts separately from the stricter source checker.
Preserve pinless hardware identities, unassigned plated pads and DRC
findings without waiving or modifying the original source.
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
from circuit2vult.kicad import parse_kicad_xml
from circuit2vult.kicad_hierarchy import inspect_hierarchy_with_coverage
from scripts.check_len_mixer1_intake import anonymous_pads,review_xml,REVISION

HASHES={"Mixer2.kicad_sch":"665d4fedee17865ffb4ffc10e49aa03199b17516153d5dc8002c014439f1e123",
        "PanelPower.kicad_sch":"1c6405c3ca437c4875fae577af67c9ea1a92deb933b901e1b1ee36a314c3ffda",
        "Mixer2.kicad_pcb":"8adb2f657bd3cc73d648b8535a91a64ca4e93e882ed4973c13566d08388c2e0d",
        "Mixer2.kicad_pro":"32182c626641a23517c0d43672a04da1e4298e814c374eacb9f7e2c0cc7e87b4",
        "README.md":"e4e4474522e9678205dd7a9fbce6298980995594f1537e516924cb78869d4651"}


def pinned(directory):
    out={}
    for name,expected in HASHES.items():
        p=Path(directory)/name
        if p.is_symlink() or not p.is_file():raise ValueError("Missing pinned source: "+name)
        data=p.read_bytes()
        if sha256(data).hexdigest()!=expected:raise ValueError("Pinned source byte identity differs: "+name)
        out[name]=data
    if b"Creative Commons Attribution 4.0 International License" not in out["README.md"]:
        raise ValueError("Reviewed author license absent.")
    return out


def export_xml(files):
    sources={n:b for n,b in files.items() if n.endswith(".kicad_sch")}
    with TemporaryDirectory() as tmp:
        p=Path(tmp)
        for n,b in sources.items():(p/n).write_bytes(b)
        env=dict(os.environ)
        for k in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            q=p/k;q.mkdir();env[k]=str(q)
        q=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o","fresh.xml","Mixer2.kicad_sch"],
                         cwd=p,env=env,capture_output=True,check=True,timeout=60)
        if any((p/n).read_bytes()!=b for n,b in sources.items()):raise ValueError("CAD altered source.")
        return (p/"fresh.xml").read_bytes(),(q.stdout+q.stderr).decode(errors="replace").strip()


def pinless_inventory(xml):
    root=parse_kicad_xml(xml);rows=[]
    for p in root.findall("components/comp"):
        units=p.findall("units/unit")
        if units and all(not u.findall("pins/pin") for u in units):
            lib=p.find("libsource")
            rows.append({"reference":p.get("ref"),"value":p.findtext("value"),"library":lib.get("lib"),"part":lib.get("part"),
                         "footprint":p.findtext("footprint"),
                         "exclude_from_board":any(v.get("name")=="exclude_from_board" for v in p.findall("property")),
                         "exclude_from_bom":any(v.get("name")=="exclude_from_bom" for v in p.findall("property"))})
    return rows


def measure(directory):
    files=pinned(directory);schematics={n:b for n,b in files.items() if n.endswith(".kicad_sch")}
    closure=verify_hierarchy_dependencies(schematics,"Mixer2.kicad_sch");xml,diagnostic=export_xml(files)
    try:
        _,coverage=inspect_hierarchy_with_coverage(xml)
        strict={"status":"observed","coverage":coverage}
    except ValueError as e:strict={"status":"refused","reason":str(e)}
    try:board={"status":"observed","result":compare_schematic_pcb(xml,files["Mixer2.kicad_pcb"])}
    except ValueError as e:board={"status":"refused","reason":str(e)}
    return {"scope":"pinned_original_mixer2_hierarchy_intake_not_certified","source_revision":REVISION,"source_sha256":HASHES,
            "native_dependencies":closure,"cad_export_diagnostic":diagnostic,"review_XML_sha256":sha256(xml).hexdigest(),
            "literal_unique_contact_inventory":review_xml(xml),"pinless_components":pinless_inventory(xml),
            "strict_schematic":strict,"strict_board":board,"anonymous_board_pads":anonymous_pads(files["Mixer2.kicad_pcb"]),
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))
