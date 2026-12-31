"""Audit the pinned Mixer1 original without repairing its source annotations.

CAD export produced a real annotation warning; the same-revision PCB has
unassigned anonymous plated pads. Keep both refusals and record only observed
facts. This is not a complete-source certificate or playable model.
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
from circuit2dsp.native_hierarchy_source import _parse_native,_literal,verify_hierarchy_dependencies
from circuit2dsp.native_pcb_pair import _children,_field,compare_schematic_pcb
from circuit2vult.kicad import parse_kicad_xml

REVISION="df2c9bce0b41f2facde5b948054e239a5dcf9d07"
HASHES={"Mixer1.kicad_sch":"0a4152c7f589678bf9f6dbf1b17df29a68ed0fb2a2db5716a85bc321c571be8c",
        "Mixer1.kicad_pcb":"23aa3118b600efd68cbc49cf5f4ae211d7f8bc53d1d47465a545d1eea1c692e9",
        "Mixer1.kicad_pro":"3e7f94c4e2519455b30534415a02d23d0c5a5c5d0644b1e7c929bf8235cc66b4",
        "README.md":"f84a3caeee2a0df0255d3c28b57e2cb695c3ba81239886b51c58ea8b3de24c91"}


def pinned(directory):
    directory=Path(directory);out={}
    for name,digest in HASHES.items():
        p=directory/name
        if p.is_symlink() or not p.is_file():raise ValueError("Missing pinned original: "+name)
        b=p.read_bytes()
        if sha256(b).hexdigest()!=digest:raise ValueError("Pinned original byte identity differs: "+name)
        out[name]=b
    if b"Creative Commons Attribution 4.0 International License" not in out["README.md"]:
        raise ValueError("Reviewed author license absent.")
    return out


def native_annotation(schematic):
    root=_parse_native(schematic,"kicad_sch")
    refs=[]
    for symbol in _children(root,"symbol"):
        p=[v for v in _children(symbol,"property") if len(v)>2 and _literal(v[1])=="Reference"]
        if len(p)!=1:raise ValueError("Unexpected placed reference declaration.")
        ref=_literal(p[0][2]);refs.append(ref)
    return {"placed_symbol_count":len(refs),"unresolved_reference_properties":sorted(x for x in refs if x.endswith("?"))}


def anonymous_pads(board):
    root=_parse_native(board,"kicad_pcb");rows=[]
    for f in _children(root,"footprint"):
        ref=_field(f,"Reference")
        for pad in _children(f,"pad"):
            if len(pad)<3:raise ValueError("Malformed board pad.")
            if _literal(pad[1])=="":rows.append({"reference":ref,"type":pad[2],"net_declaration":bool(_children(pad,"net"))})
    return sorted(rows,key=lambda x:(x["reference"],x["type"]))


def review_xml(data):
    root=parse_kicad_xml(data)
    parts=root.findall("components/comp");nets=root.findall("nets/net")
    refs=[c.get("ref") for c in parts]
    if len(set(refs))!=len(refs):raise ValueError("Duplicate exported component reference.")
    declared={(c.get("ref"),p.get("num")) for c in parts for p in c.findall("units/unit/pins/pin")}
    contacts=[(p.get("ref"),p.get("pin")) for n in nets for p in n.findall("node")]
    if len(set(contacts))!=len(contacts):raise ValueError("Duplicate exported XML contact.")
    return {"components":len(parts),"nets":len(nets),"contacts":len(contacts),
            "declared_unit_contacts":len(declared),"declared_missing_from_xml":[list(x) for x in sorted(declared-set(contacts))],
            "observed_without_unit_declaration":[list(x) for x in sorted(set(contacts)-declared)],
            "explicitly_excluded_refs":[c.get("ref") for c in parts if any(x.get("name")=="exclude_from_board" for x in c.findall("property"))]}


def measure(directory):
    files=pinned(directory)
    native=files["Mixer1.kicad_sch"];board=files["Mixer1.kicad_pcb"]
    closure=verify_hierarchy_dependencies({"Mixer1.kicad_sch":native},"Mixer1.kicad_sch")
    with TemporaryDirectory() as tmp:
        p=Path(tmp);(p/"Mixer1.kicad_sch").write_bytes(native)
        env=dict(os.environ)
        for k in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            d=p/k;d.mkdir();env[k]=str(d)
        cmd=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o","fresh.xml","Mixer1.kicad_sch"],
                           cwd=p,env=env,capture_output=True,timeout=60)
        if cmd.returncode or not (p/"fresh.xml").is_file():raise ValueError("Native CAD export did not create review XML.")
        if (p/"Mixer1.kicad_sch").read_bytes()!=native:raise ValueError("CAD changed the source.")
        xml=(p/"fresh.xml").read_bytes()
        diagnostic=(cmd.stdout+cmd.stderr).decode(errors="replace").strip()
        if "schematic has annotation errors" not in diagnostic:raise ValueError("Original annotation warning no longer reproduced.")
    try:compare_schematic_pcb(xml,board)
    except ValueError as e:
        board_refusal=str(e)
        if board_refusal!="Anonymous electrical board pad.":raise
    else:raise ValueError("Expected original board refusal absent.")
    return {"scope":"pinned_original_mixer1_blocked_native_source_review_only",
            "source_revision":REVISION,"source_sha256":HASHES,"native_dependencies":closure,
            "annotation":native_annotation(native),"cad_export_exit":cmd.returncode,"cad_export_diagnostic":diagnostic,
            "review_XML_sha256":sha256(xml).hexdigest(),"review_XML":review_xml(xml),
            "anonymous_board_pads":anonymous_pads(board),"original_board_comparison_refusal":board_refusal,
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))
