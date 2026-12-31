"""Resolve exact Switches comparator residual as mechanical metadata only."""
import argparse,json,sys
from pathlib import Path
from hashlib import sha256
from xml.etree.ElementTree import tostring
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_switches_intake import pinned,export_xml
from circuit2dsp.native_pcb_pair import compare_pinned_reviewed_schematic_pcb,_children,_field
from circuit2dsp.native_hierarchy_source import _parse_native,_literal
from circuit2vult.kicad import parse_kicad_xml
HOLES={"H2","H4","H7","H9"};GRAPHICS={"G1","G3","G5","G6"}
def classify(xml,pcb):
    audit=compare_pinned_reviewed_schematic_pcb(xml,pcb)
    root=parse_kicad_xml(xml);b=_parse_native(pcb,"kicad_pcb")
    parts={v.get("ref"):v for v in root.findall("components/comp")};footprints={_field(v,"Reference"):v for v in _children(b,"footprint")}
    rows=[]
    for ref in sorted(HOLES):
        c=parts[ref];f=footprints[ref]
        flags=[v.get("name") for v in c.findall("property") if v.get("name") in ("exclude_from_board","exclude_from_bom")]
        if (flags!=["exclude_from_bom"] or c.findtext("value")!="MountingHole_M3" or
            c.findtext("footprint")!="-lmp-holes:MountingHole_PCB_3.2mm_M3" or c.findall("units/unit/pins/pin")):
            raise ValueError("Exact schematic mechanical declaration differs.")
        if _literal(f[1])!=c.findtext("footprint") or _field(f,"Value")!=c.findtext("value"):raise ValueError("Exact mechanical footprint differs.")
        pad,=_children(f,"pad")
        if (_literal(pad[1])!="" or pad[2]!="np_thru_hole" or pad[3]!="circle" or _children(pad,"net")
            or _children(pad,"drill")!=[["drill","3.2"]] or _children(pad,"size")!=[["size","3.2","3.2"]]):
            raise ValueError("Exact non-plated mechanical hole differs.")
        rows.append({"ref":ref,"schematic_value":c.findtext("value"),"board_value":_field(f,"Value"),"footprint":_literal(f[1]),
                     "drill_mm":3.2,"nonplated":True,"pin":None,"net":None})
    graphics=[]
    for ref in sorted(GRAPHICS):
        f=footprints[ref];attrs=_children(f,"attr")
        if ref in parts or _children(f,"pad") or len(attrs)!=1 or "board_only" not in attrs[0]:raise ValueError("Exact board-only graphic differs.")
        graphics.append({"ref":ref,"value":_field(f,"Value"),"footprint":_literal(f[1]),"board_only":True,"pads":0})
    if set(audit["differences"]["unexplained_refs_without_explicit_units"])!=HOLES or set(audit["differences"]["unexplained_schematic_refs_without_board_pads"])!=HOLES:
        raise ValueError("Original comparator residual differs.")
    return {"scope":"exact_Switches_metadata_mechanical_positions_attribution_only","original_comparator_declared_facts_match":audit["declared_facts_match"],
        "electrical_partition_match":audit["connectivity_partition_match"],"board_sha256":audit["pcb_sha256"],
        "classified_mechanical_positions":rows,"classified_board_only_graphics":graphics,
        "general_waiver":False,"default_gate_changed":False,"copper_continuity_verified":False,"source_certified":False,"physical_fidelity":"not_run"}
def measure(directory):
    files=pinned(directory);xml,diag=export_xml(files)
    if diag:raise ValueError("Unexpected native CAD diagnostic.")
    return classify(xml,files["Switches.kicad_pcb"])
if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--directory",type=Path,required=True);p=a.parse_args()
    print(json.dumps(measure(p.directory),indent=2,allow_nan=False))
