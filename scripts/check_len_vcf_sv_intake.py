"""Pinned original State-Variable VCF source intake, without inferred behavior."""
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
    "PanelPower.kicad_sch": "408b2980168f6cd5af7fd492e022f5a7701415f5b75db27ae770186ec9c45cd2",
    "README.md": "dd06f2f85cd5e0eb539e8b044e17411bf6833d75fa00ad84edea271cfd4ff876",
    "VCF-SV-BOM.csv": "a95674a991dfbb968fd59cab1cce7a036985ee7c272f9fd1893033fcf4fa91e3",
    "VCF-SV.kicad_pcb": "599aa559ecc06c1970ed9ef34abfd17ae341a4b106c6ebb8a531661940452334",
    "VCF-SV.kicad_pro": "05a82b99723bdc3c3128f1e95c9539be1869ad27abc0edcfaf85e06072369992",
    "VCF-SV.kicad_sch": "5f3ceb913540d62fd977dbc3882d50008e5b41529c941484c66955f1fbed6a9b",
    "schematic.pdf": "8fc08152026f2c8120970cfc5f6ff7bb643141f2f2151bb4a1cac638175ab91e"
}
GIT_HASHES={
    "PanelPower.kicad_sch": "d2407389156b96cc672798e15f0b873fae6e083b",
    "README.md": "a56cd5ccd58e4123834595dff00a2c07dcb12c39",
    "VCF-SV-BOM.csv": "1ced183c26c7b37851bedf9fde19421da776d7e0",
    "VCF-SV.kicad_pcb": "7d109e59ac064ac3e897cd50eaa16c37917fa910",
    "VCF-SV.kicad_pro": "bba963cec41c58fb26f67a84f99fb237fd4e6ee3",
    "VCF-SV.kicad_sch": "19776ed65092a37caba42ee1ae9797260cdd71e5",
    "schematic.pdf": "8ce442f7dd19e18581e0f34de0c7d29313c080ec"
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
             "-o","fresh.xml","VCF-SV.kicad_sch"],cwd=p,env=env,capture_output=True,check=True,timeout=60)
        if any((p/name).read_bytes()!=b for name,b in sources.items()):raise ValueError("CAD modified source.")
        return (p/"fresh.xml").read_bytes(),(result.stdout+result.stderr).decode(errors="replace").strip()


def measure(directory):
    files=pinned(directory)
    closure=verify_hierarchy_dependencies({n:b for n,b in files.items() if n.endswith(".kicad_sch")},
                                           "VCF-SV.kicad_sch")
    xml,diagnostic=export_xml(files)
    try:
        _,coverage=inspect_hierarchy_with_coverage(xml);strict={"status":"observed","coverage":coverage}
    except ValueError as e:strict={"status":"refused","reason":str(e)}
    try:board={"status":"observed","result":compare_schematic_pcb(xml,files["VCF-SV.kicad_pcb"])}
    except ValueError as e:board={"status":"refused","reason":str(e)}
    try:anonymous={"status":"observed","inventory":anonymous_pads(files["VCF-SV.kicad_pcb"])}
    except ValueError as e:anonymous={"status":"refused","reason":str(e)}
    return {"scope":"pinned_original_CEM3320_VCF_SV_hierarchy_intake_not_certified","source_revision":REVISION,
            "source_sha256":HASHES,"source_git_blob_sha1":GIT_HASHES,"native_dependencies":closure,
            "cad_export_diagnostic":diagnostic,"review_XML_sha256":sha256(xml).hexdigest(),
            "literal_unique_contact_inventory":review_xml(xml),"pinless_components":pinless_inventory(xml),
            "strict_schematic":strict,"strict_board":board,"anonymous_board_pads":anonymous,
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))
