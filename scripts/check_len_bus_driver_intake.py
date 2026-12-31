"""Pinned original Len Popp Bus Driver source and numbered PCB review.

A matched partition is not evidence of copper continuity, intended labels,
bus electrical behavior, or a playable device. Preserve every mismatch.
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
from scripts.check_len_mixer1_intake import native_annotation,anonymous_pads,review_xml,REVISION

HASHES={"Bus-Driver.kicad_sch":"83cca1fde643c69bf97a952a67bd6b9100f731458a2dda57c93ecabe42322cfe",
        "Bus-Driver.kicad_pcb":"cbb83abba36eb84be3dfdd10cc7e07ac24a1731816c5752ba547eebf224d9879",
        "Bus-Driver.kicad_pro":"be150dc3cf3e2886a9e62ef6e7512700f560fed5fda1d6482912da1f93d55962",
        "README.md":"4663d3c91e2208aac41bf6e3ecc5a1a4d0456550d95360719f142136170dbad2"}


def pinned(directory):
    out={}
    for name,expected in HASHES.items():
        p=Path(directory)/name
        if p.is_symlink() or not p.is_file():raise ValueError("Missing pinned original: "+name)
        data=p.read_bytes()
        if sha256(data).hexdigest()!=expected:raise ValueError("Pinned original byte identity differs: "+name)
        out[name]=data
    if b"Creative Commons Attribution 4.0 International License" not in out["README.md"]:
        raise ValueError("Reviewed author license absent.")
    return out


def measure(directory):
    files=pinned(directory);native=files["Bus-Driver.kicad_sch"];board=files["Bus-Driver.kicad_pcb"]
    closure=verify_hierarchy_dependencies({"Bus-Driver.kicad_sch":native},"Bus-Driver.kicad_sch")
    with TemporaryDirectory() as tmp:
        p=Path(tmp)
        for name,data in files.items():
            if name!="README.md":(p/name).write_bytes(data)
        env=dict(os.environ)
        for key in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            q=p/key;q.mkdir();env[key]=str(q)
        cmd=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o","fresh.xml","Bus-Driver.kicad_sch"],
                           cwd=p,env=env,capture_output=True,check=True,timeout=60)
        if any((p/name).read_bytes()!=data for name,data in files.items() if name!="README.md"):
            raise ValueError("CAD altered original source snapshot.")
        xml=(p/"fresh.xml").read_bytes()
    return {"scope":"pinned_original_bus_driver_native_and_declared_pads_only","source_revision":REVISION,
            "source_sha256":HASHES,"native_dependencies":closure,"annotation":native_annotation(native),
            "cad_export_diagnostic":(cmd.stdout+cmd.stderr).decode(errors="replace").strip(),
            "review_XML_sha256":sha256(xml).hexdigest(),"review_XML":review_xml(xml),
            "anonymous_board_pads":anonymous_pads(board),"board_comparison":compare_schematic_pcb(xml,board),
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))
