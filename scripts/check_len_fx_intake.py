"""Pinned original Accu-Bell ABE-01 effects module source intake, without inferred behavior."""
import argparse
from hashlib import sha1,sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.native_hierarchy_source import verify_hierarchy_dependencies
from circuit2dsp.native_pcb_pair import compare_schematic_pcb
from circuit2vult.kicad_hierarchy import inspect_hierarchy_with_coverage
from scripts.check_len_mixer1_intake import anonymous_pads,review_xml,REVISION
from scripts.check_len_mixer2_intake import pinless_inventory

HASHES={
    "README.md": "7f36c0af83e682b7e7b77dd351d0c1db1136a83841f50c9fd667de02ceae3478",
    "FX.kicad_sch": "3f7a4f8147f459e26062132d54cc77c01c3bce3935480e4d8cce018e27653222",
    "PanelPower.kicad_sch": "63f83da9b5d39f413b1e32db4e9d0b1ec1894c26c77b6fb458074547232ccec8",
    "FX.kicad_pcb": "4de73a6824cfae36efdfcd07e6ac278475cc520731139970c0478583622be84d",
    "FX.kicad_pro": "6cefdbf465aeffa86bbea29dcba7c8a0bc8dcb3a18e235809a0218b33f481c9b",
    "FX-BOM.csv": "5473e9ac54056c6dfa49178262372441f0ac6214289dc3cdfa82966fabba488e",
    "schematic.pdf": "79703983662fba50313308b43f28c45e8301830e795fc5388a22ca82724af564"
}
GIT_HASHES={
    "README.md": "b9fe288717a2a16a0e38273ae22fb453927e4b68",
    "FX.kicad_sch": "379212518eac01770c041b8f7216d65d0322a337",
    "PanelPower.kicad_sch": "e8cd10102e6de4c7cef484a0d690d84572f175e3",
    "FX.kicad_pcb": "c062eb7c55169fffd71b4ad8c13ab29b762ad96c",
    "FX.kicad_pro": "a0383cd16b868db16d475110c57c75fa6b225937",
    "FX-BOM.csv": "c327c054146d085712f4555965b8d7506ee2ebbe",
    "schematic.pdf": "ef0bc67560bf70d11a1cab946a5068102c4e07d3"
}

def pinned(directory):
    files={}
    for name,digest in HASHES.items():
        p=Path(directory)/name
        if p.is_symlink() or not p.is_file():raise ValueError("Missing pinned source: "+name)
        b=p.read_bytes()
        if sha256(b).hexdigest()!=digest or sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=GIT_HASHES[name]:
            raise ValueError("Exact original source differs: "+name)
        files[name]=b
    if b"Creative Commons Attribution 4.0 International License" not in files["README.md"]:
        raise ValueError("Author license absent.")
    return files


def export_xml(files):
    sources={n:b for n,b in files.items() if n.endswith(".kicad_sch")}
    with TemporaryDirectory() as tmp:
        p=Path(tmp)
        for name,b in sources.items():(p/name).write_bytes(b)
        env=dict(os.environ)
        for k in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            q=p/k;q.mkdir();env[k]=str(q)
        result=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml",
             "-o","fresh.xml","FX.kicad_sch"],cwd=p,env=env,capture_output=True,check=True,timeout=60)
        if any((p/name).read_bytes()!=b for name,b in sources.items()):raise ValueError("CAD modified source.")
        return (p/"fresh.xml").read_bytes(),(result.stdout+result.stderr).decode(errors="replace").strip()


def measure(directory):
    files=pinned(directory)
    closure=verify_hierarchy_dependencies({n:b for n,b in files.items() if n.endswith(".kicad_sch")},
                                           "FX.kicad_sch")
    xml,diagnostic=export_xml(files)
    try:
        _,coverage=inspect_hierarchy_with_coverage(xml);strict={"status":"observed","coverage":coverage}
    except ValueError as e:strict={"status":"refused","reason":str(e)}
    try:board={"status":"observed","result":compare_schematic_pcb(xml,files["FX.kicad_pcb"])}
    except ValueError as e:board={"status":"refused","reason":str(e)}
    try:anonymous={"status":"observed","inventory":anonymous_pads(files["FX.kicad_pcb"])}
    except ValueError as e:anonymous={"status":"refused","reason":str(e)}
    notes=files["README.md"]
    if b"Accu-Bell Effector" not in notes or b"echo is mono, output to both channels"not in notes or b"connector's pins are too short"not in notes:
        raise ValueError("Original effect and connector boundaries differ")
    r=ET.fromstring(xml);a1=next(c for c in r.findall("components/comp")if c.get("ref")=="A1")
    terminals=[{"pin":int(p.get("pin")),"name":p.get("pinfunction"),"net":n.get("name")}for n in r.findall("nets/net")for p in n.findall("node")if p.get("ref")=="A1"]
    if a1.findtext("value")!="ABE-01"or sorted(t["pin"]for t in terminals)!=list(range(1,14)):
        raise ValueError("Original ABE-01 declared terminal population differs")
    return {"scope":"pinned_original_AccuBell_FX_hierarchy_intake_not_certified","source_revision":REVISION,
            "source_sha256":HASHES,"source_git_blob_sha1":GIT_HASHES,"native_dependencies":closure,
            "cad_export_diagnostic":diagnostic,"review_XML_sha256":sha256(xml).hexdigest(),
            "literal_unique_contact_inventory":review_xml(xml),"pinless_components":pinless_inventory(xml),
            "strict_schematic":strict,"strict_board":board,"anonymous_board_pads":anonymous,
            "author_module_placement_alternative_unresolved":True,"author_echo_mono_duplicated_to_stereo_outputs":True,
            "external_ABE01_declared_terminals":sorted(terminals,key=lambda x:x["pin"]), "external_DSP_implementation_available_in_reviewed_assets":False,"mechanical_panel_separate_not_electrical_hierarchy":True,
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))
