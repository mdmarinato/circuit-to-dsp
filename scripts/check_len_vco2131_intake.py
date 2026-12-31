"""Pinned original SSI2131 analog VCO source intake, without inferred behavior."""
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
    "README.md": "de88ebd92ce0c0a4411718fbe5c33be7a285040fa18285d0b9f50afb789aa48a",
    "Panel.kicad_sch": "77d8748e909322a8a2d8eea8f72f5896b7b7b3ed828d77874068790d056215ff",
    "Power.kicad_sch": "c06a653974e4cc120ae3a2b94a76dd77400ab72008b8b8e0ff60b5b82fe35264",
    "VCO-2131-BOM.csv": "5e3cbf040cb2f8add257b06d54ff002a8ceffd19f4ee409143838eaf55c5725a",
    "VCO-2131.kicad_pcb": "808703d9cd2d56d4df69a41bded883b32372f2d86cd4854c6c46d1c41b6275e1",
    "VCO-2131.kicad_pro": "6ca11eaa964223f945689d0ba01c2554b46f59956625c9e93690e5d7ab4b3d6f",
    "VCO-2131.kicad_sch": "c57a6b9f2e9040a4cf3d2f4cd73c71ba1933d53bf348cc0cb4d8edd7a9fdc651",
    "calibration.md": "c17a047e5cd1762f07bed0d2aebf7738a9f4520fce70b13b9a051fa84edb7b5b",
    "schematic.pdf": "48205202b3c7ec92a9dab850f9e9ca5161c0ebf7809355c52cdb5d052a0b1bf6"
}
GIT_HASHES={
    "README.md": "6b765b234b63cf7ed9ff11b1bfbdc6c22f37a3f3",
    "Panel.kicad_sch": "c899b4387ab4ed19445a6833706f232439664552",
    "Power.kicad_sch": "5077773b874190ada37fe163058309ef886fdd49",
    "VCO-2131-BOM.csv": "27aa972cb986df9d7b8679468a6b5a19613f9a9c",
    "VCO-2131.kicad_pcb": "75f32c19954f682e3851ebf62fb08b0a65537f38",
    "VCO-2131.kicad_pro": "f950dff321d87588cb83a30bbfd94d9415e49617",
    "VCO-2131.kicad_sch": "5f06e38ac9c433157138d6f74f45ee2d01ede9c4",
    "calibration.md": "d7a180c63726633acf1797f1cc63a093d517d592",
    "schematic.pdf": "172c6ec6c697cb4721cd067de055ee1d582ffacf"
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
             "-o","fresh.xml","VCO-2131.kicad_sch"],cwd=p,env=env,capture_output=True,check=True,timeout=60)
        if any((p/name).read_bytes()!=b for name,b in sources.items()):raise ValueError("CAD modified source.")
        return (p/"fresh.xml").read_bytes(),(result.stdout+result.stderr).decode(errors="replace").strip()


def measure(directory):
    files=pinned(directory)
    closure=verify_hierarchy_dependencies({n:b for n,b in files.items() if n.endswith(".kicad_sch")},
                                           "VCO-2131.kicad_sch")
    xml,diagnostic=export_xml(files)
    try:
        _,coverage=inspect_hierarchy_with_coverage(xml);strict={"status":"observed","coverage":coverage}
    except ValueError as e:strict={"status":"refused","reason":str(e)}
    try:board={"status":"observed","result":compare_schematic_pcb(xml,files["VCO-2131.kicad_pcb"])}
    except ValueError as e:board={"status":"refused","reason":str(e)}
    try:anonymous={"status":"observed","inventory":anonymous_pads(files["VCO-2131.kicad_pcb"])}
    except ValueError as e:anonymous={"status":"refused","reason":str(e)}
    readme=files["README.md"];calibration=files["calibration.md"]
    if b"older version of the PCB. The sub-oscillator circuit does not work" not in readme or b"tracking over 9 octaves" not in calibration:
        raise ValueError("Original revision/calibration boundary differs.")
    return {"scope":"pinned_original_SSI2131_VCO_hierarchy_intake_not_certified","source_revision":REVISION,
            "source_sha256":HASHES,"source_git_blob_sha1":GIT_HASHES,"native_dependencies":closure,
            "cad_export_diagnostic":diagnostic,"review_XML_sha256":sha256(xml).hexdigest(),
            "literal_unique_contact_inventory":review_xml(xml),"pinless_components":pinless_inventory(xml),
            "strict_schematic":strict,"strict_board":board,"anonymous_board_pads":anonymous,
            "author_old_middle_board_suboscillator_refusal":True,"author_calibration_observation_not_independently_measured":True,
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))
