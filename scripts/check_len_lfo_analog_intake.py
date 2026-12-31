"""Pinned original Dual Analog LFO source intake, without inferred behavior."""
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
 "LFO-Analog.kicad_pcb":"5f86ecd44098c82a394d5b44676d932cb91fb05ea7f58d857b9b7ed288c5c024",
 "LFO-Analog.kicad_pro":"71dc1fd21ae7fbb35970eb8f810c4fdcf1c8537022577f541b4414ceba919771",
 "LFO-Analog.kicad_sch":"8b763529755088796b7fd41a375cad2fc8e5f29cd3af5a5c803bdf722aea73e2",
 "PanelPower.kicad_sch":"b4fdad1d380480be5a86dd520fd4bada580939af5bf86208e0772c3126e469bb",
 "README.md":"5a15d75d0c049bc7964ca1dbc5ae42285764b3c248e41895108c59152272b748",
 "bom.csv":"855579b14cbf6a197326a587e43306b2e11133127ad4210b577283aa43ae9121",
 "schematic.pdf":"050e945b7a36607dad6fa9b5b117203ba02d51bbf7c90399c2538ea0df084bb6",
}
GIT_HASHES={
 "LFO-Analog.kicad_pcb":"a5f719c564e0744c66cc486e59e6ec53bdb255c2",
 "LFO-Analog.kicad_pro":"2c31be6a84d8cb7cd2587320d2db5be5b7a06b3b",
 "LFO-Analog.kicad_sch":"90a18ecc88d8e9b78d4c8a4b16c2fc4203b68b79",
 "PanelPower.kicad_sch":"8350cc38ddd19efa434c9b1acd6191843f480123",
 "README.md":"49401fe7b453e07036c5ab8ee4fbe4e638d72359",
 "bom.csv":"7641c2c63a818848d8942988ebe21bee4cb6021b",
 "schematic.pdf":"f073dcfa1822319875414310fe1f6ddb555f7042",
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
             "-o","fresh.xml","LFO-Analog.kicad_sch"],cwd=p,env=env,capture_output=True,check=True,timeout=60)
        if any((p/name).read_bytes()!=b for name,b in sources.items()):raise ValueError("CAD modified source.")
        return (p/"fresh.xml").read_bytes(),(result.stdout+result.stderr).decode(errors="replace").strip()


def measure(directory):
    files=pinned(directory)
    closure=verify_hierarchy_dependencies({n:b for n,b in files.items() if n.endswith(".kicad_sch")},
                                           "LFO-Analog.kicad_sch")
    xml,diagnostic=export_xml(files)
    try:
        _,coverage=inspect_hierarchy_with_coverage(xml);strict={"status":"observed","coverage":coverage}
    except ValueError as e:strict={"status":"refused","reason":str(e)}
    try:board={"status":"observed","result":compare_schematic_pcb(xml,files["LFO-Analog.kicad_pcb"])}
    except ValueError as e:board={"status":"refused","reason":str(e)}
    try:anonymous={"status":"observed","inventory":anonymous_pads(files["LFO-Analog.kicad_pcb"])}
    except ValueError as e:anonymous={"status":"refused","reason":str(e)}
    return {"scope":"pinned_original_dual_analog_LFO_hierarchy_intake_not_certified","source_revision":REVISION,
            "source_sha256":HASHES,"source_git_blob_sha1":GIT_HASHES,"native_dependencies":closure,
            "cad_export_diagnostic":diagnostic,"review_XML_sha256":sha256(xml).hexdigest(),
            "literal_unique_contact_inventory":review_xml(xml),"pinless_components":pinless_inventory(xml),
            "strict_schematic":strict,"strict_board":board,"anonymous_board_pads":anonymous,
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))
