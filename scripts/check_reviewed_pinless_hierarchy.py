"""Audit exact strict gate refusal causes on pinned native source; no waiver."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2vult.kicad import parse_kicad_xml
from circuit2vult.kicad_hierarchy import _component_binding,_sheets,_reviewed_mechanical_libraries,inspect_hierarchy_with_coverage
from scripts.check_len_switches_intake import pinned as switches_pinned,export_xml as switches_xml
from scripts.check_len_filter2_intake import pinned as filter_pinned,export_xml as filter_xml
from scripts.check_len_mixer1_intake import review_xml
from scripts.check_len_mixer2_intake import pinless_inventory
def diagnose(xml):
    root=parse_kicad_xml(xml);paths=_sheets(root);mechanical=_reviewed_mechanical_libraries(root)
    cables=[lib for lib in root.findall("libparts/libpart") if (lib.get("lib"),lib.get("part"))==("-lmp-synth","Cable_Eurorack_10")]
    allow_cable=(len(root.findall("libparts"))==len(cables)==1 and all(not len(pins) for pins in cables[0].findall("pins"))
        and len(cables[0].findall('fields/field[@name="Footprint"]'))==1 and cables[0].findtext('fields/field[@name="Footprint"]')=="-lmp-misc:NoFootprint")
    holes=[lib for lib in root.findall("libparts/libpart") if (lib.get("lib"),lib.get("part"))==("Mechanical","MountingHole")]
    allow_hole=len(root.findall("libparts"))==len(holes)==1 and all(not len(pins) for pins in holes[0].findall("pins"))
    pinless={p["reference"]:p for p in pinless_inventory(xml)}
    accepted=[];refused=[]
    for p in root.findall("components/comp"):
        ref=p.get("ref")
        try:_,pins=_component_binding(p,paths,allow_hole,allow_cable,mechanical)
        except ValueError as e:
            refused.append({"ref":ref,"reason":str(e),"pinless":pinless.get(ref)})
        else:accepted.append({"ref":ref,"declared_contacts":len(pins)})
    try:inspect_hierarchy_with_coverage(xml)
    except ValueError as e:overall={"status":"refused","reason":str(e)}
    else:overall={"status":"observed"}
    return {"strict_gate":overall,"per_component_refused":refused,
            "per_component_accepted_count":len(accepted),"per_component_accepted_contacts":sum(p["declared_contacts"] for p in accepted),
            "literal_coverage":review_xml(xml),"source_certified":False,"physical_fidelity":"not_run"}
def measure(switches,filter2):
    rows=[]
    for name,directory,reader,export in (("Switches",switches,switches_pinned,switches_xml),("Filter2",filter2,filter_pinned,filter_xml)):
        raw,diag=export(reader(directory))
        if diag:raise ValueError("Unexpected CAD diagnostic.")
        rows.append({"source":name,**diagnose(raw)})
    return {"scope":"exact_current_hierarchy_gate_component_attribution_only","rows":rows,
            "general_pinless_waiver":False,"source_certified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--switches",type=Path,required=True);p.add_argument("--filter2",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.switches,a.filter2),indent=2,allow_nan=False))
