"""Pinned original Quad VCA source intake, without inferred behavior."""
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
    "Controls.kicad_sch": "daf68a922b0ce6ce89a96e1da982666ce3cc570ef125b477421971987d5ef14d",
    "Power.kicad_sch": "648308a4b614e9fb13058beeb1f1dc27bdb00e8c7f2ad45ebce117609882aa05",
    "README.md": "1b28d8a99b0595e0032d65375b07e4e1ee4f0262974c072db2c9e66e79f8d625",
    "VCA-4-BOM.csv": "a807dab84d62c897f2e4deec1e772b2cd78367d278cf1fb4650e058a84c11693",
    "VCA-4.kicad_pcb": "bcab276d3fdc2efb00f967a97e0feb81d43fdcfdecca5e7237634c4bb1b694d3",
    "VCA-4.kicad_pro": "5270cf34325c5c18429d63c43b924877316ade3ba871751b7beee46ba524ec5e",
    "VCA-4.kicad_sch": "62b02db726b7c0c7da07037cd2b2e10de2d40ca3b84ac0da8a06b52ce9b1d241",
    "schematic.pdf": "b745b828b1ddfd5f845e18fc1d1dcda3185bf0f3b3b43e11c64d0b8d4d470cba"
}
GIT_HASHES={
    "Controls.kicad_sch": "55c69442dabed2cf27aaf06659b8fa17c2c00901",
    "Power.kicad_sch": "8ac830aca26d2c7fb318b4b1310e87cfb984bf01",
    "README.md": "731159154e70147b6fb91444c85957dd45c93b3d",
    "VCA-4-BOM.csv": "cb302eca6d903a3a4a5741c71c18a9d40d671511",
    "VCA-4.kicad_pcb": "47917ee869720093419beaa2cd5abf6e52672fea",
    "VCA-4.kicad_pro": "6230b498df20bc838c8d04f4a97255539daa51bc",
    "VCA-4.kicad_sch": "f3d34dfb9c862f6137bf45f974168c82e31ab40a",
    "schematic.pdf": "5788e2ba50633e1e2bf047347d0a73eda6e9d5e7"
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
             "-o","fresh.xml","VCA-4.kicad_sch"],cwd=p,env=env,capture_output=True,check=True,timeout=60)
        if any((p/name).read_bytes()!=b for name,b in sources.items()):raise ValueError("CAD modified source.")
        return (p/"fresh.xml").read_bytes(),(result.stdout+result.stderr).decode(errors="replace").strip()


def measure(directory):
    files=pinned(directory)
    closure=verify_hierarchy_dependencies({n:b for n,b in files.items() if n.endswith(".kicad_sch")},
                                           "VCA-4.kicad_sch")
    xml,diagnostic=export_xml(files)
    try:
        _,coverage=inspect_hierarchy_with_coverage(xml);strict={"status":"observed","coverage":coverage}
    except ValueError as e:strict={"status":"refused","reason":str(e)}
    try:board={"status":"observed","result":compare_schematic_pcb(xml,files["VCA-4.kicad_pcb"])}
    except ValueError as e:board={"status":"refused","reason":str(e)}
    try:anonymous={"status":"observed","inventory":anonymous_pads(files["VCA-4.kicad_pcb"])}
    except ValueError as e:anonymous={"status":"refused","reason":str(e)}
    return {"scope":"pinned_original_SSI2164_quad_VCA_hierarchy_intake_not_certified","source_revision":REVISION,
            "source_sha256":HASHES,"source_git_blob_sha1":GIT_HASHES,"native_dependencies":closure,
            "cad_export_diagnostic":diagnostic,"review_XML_sha256":sha256(xml).hexdigest(),
            "literal_unique_contact_inventory":review_xml(xml),"pinless_components":pinless_inventory(xml),
            "strict_schematic":strict,"strict_board":board,"anonymous_board_pads":anonymous,
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))
