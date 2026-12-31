"""Pinned original SSI2140 four-pole VCF source intake, without inferred behavior."""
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

HASHES={
    "README.md": "1128d02d2509639a7b3fe7b60e7ad4406d61f9ad7fa4a27148e6cd4bc8f1876c",
    "PanelPower.kicad_sch": "a602edaccb74615a1d159a8cf0fe80d9c5ba75514ac6549af99d8fd6dc9ff128",
    "VCF-4P-BOM.csv": "e66115751df037f5dea788f7c74bb3c080d193fc8ff40b31abfe3685507788e1",
    "VCF-4P.kicad_pcb": "47bca103a500ea8047ddd74a108450acccf5fb63dd2c52d61f2f8a3731d5c104",
    "VCF-4P.kicad_pro": "269075fd9b22b128f271040b22e2eae50a941ae6ce418fc581d1460ef7cee93b",
    "VCF-4P.kicad_sch": "fde3f6c821a4822288122b077bb081b6cba156943ccb2ed5376d75bd2fdaa8a7",
    "schematic.pdf": "dc9bd7b21700bf490d21c517bf9f5dfa3dc17e0178768eead15973c78971d79d"
}
GIT_HASHES={
    "README.md": "ef54c0a08392484f070d4439e7842d4893cc744f",
    "PanelPower.kicad_sch": "5389221f0744c8a0d11c1b71c950933d75a65e1c",
    "VCF-4P-BOM.csv": "9a0dae4dc9a749024b05133593e282365a646bee",
    "VCF-4P.kicad_pcb": "b8574d46eeded14a472f275a3c0b889145e2c2aa",
    "VCF-4P.kicad_pro": "2a995224a4787f4330ce6480ddf7428f4011366f",
    "VCF-4P.kicad_sch": "5c733c8a608c5daedf70489327e41f2366431e1f",
    "schematic.pdf": "ac2ec7956a14933f54b9974bf885e618266e98f7"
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
             "-o","fresh.xml","VCF-4P.kicad_sch"],cwd=p,env=env,capture_output=True,check=True,timeout=60)
        if any((p/name).read_bytes()!=b for name,b in sources.items()):raise ValueError("CAD modified source.")
        return (p/"fresh.xml").read_bytes(),(result.stdout+result.stderr).decode(errors="replace").strip()


def measure(directory):
    files=pinned(directory)
    closure=verify_hierarchy_dependencies({n:b for n,b in files.items() if n.endswith(".kicad_sch")},
                                           "VCF-4P.kicad_sch")
    xml,diagnostic=export_xml(files)
    try:
        _,coverage=inspect_hierarchy_with_coverage(xml);strict={"status":"observed","coverage":coverage}
    except ValueError as e:strict={"status":"refused","reason":str(e)}
    try:board={"status":"observed","result":compare_schematic_pcb(xml,files["VCF-4P.kicad_pcb"])}
    except ValueError as e:board={"status":"refused","reason":str(e)}
    try:anonymous={"status":"observed","inventory":anonymous_pads(files["VCF-4P.kicad_pcb"])}
    except ValueError as e:anonymous={"status":"refused","reason":str(e)}
    notes=files["README.md"]
    if b"change the value of R31" not in notes or b"RV9 & RV10" not in notes or b"PPS film caps" not in notes:
        raise ValueError("Original component and calibration alternatives differ.")
    return {"scope":"pinned_original_SSI2140_four_pole_VCF_hierarchy_intake_not_certified","source_revision":REVISION,
            "source_sha256":HASHES,"source_git_blob_sha1":GIT_HASHES,"native_dependencies":closure,
            "cad_export_diagnostic":diagnostic,"review_XML_sha256":sha256(xml).hexdigest(),
            "literal_unique_contact_inventory":review_xml(xml),"pinless_components":pinless_inventory(xml),
            "strict_schematic":strict,"strict_board":board,"anonymous_board_pads":anonymous,
            "author_R31_scaling_variation_unresolved":True,"author_RV9_RV10_trim_or_fixed_resistor_alternative":True,
            "author_filter_capacitor_selection_alternatives":True,"mechanical_panel_separate_not_electrical_hierarchy":True,
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))
