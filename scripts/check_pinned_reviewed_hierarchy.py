"""Actual opt-in topology audit on exact native sources; default refusal stays."""
import argparse,json
from pathlib import Path
import sys
from xml.etree.ElementTree import tostring
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2vult.kicad_hierarchy import inspect_pinned_reviewed_hierarchy,inspect_hierarchy_with_coverage
from circuit2vult.kicad import parse_kicad_xml
from scripts.check_len_switches_intake import pinned as sp,export_xml as sx
from scripts.check_len_filter2_intake import pinned as fp,export_xml as fx
def attempt(name,directory,pinned,export):
    raw,diag=export(pinned(directory))
    if diag:raise ValueError("Unexpected native CAD diagnostic.")
    try:inspect_hierarchy_with_coverage(raw)
    except ValueError as e:default_refusal=str(e)
    else:raise ValueError("Default strict refusal changed.")
    t,c=inspect_pinned_reviewed_hierarchy(raw)
    if not c["all_declared_contacts_represented"] or c["reviewed_source"]!=name:raise ValueError("Exact coverage differs.")
    mutations=[]
    for label,change in (
        ("alter_net",lambda r:r.findall("nets/net")[0].set("name","changed")),
        ("remove_component",lambda r:r.find("components").remove(r.findall("components/comp")[0])),
        ("added_pinless_contact",lambda r:r.findall("nets/net/node")[0].set("ref",c["reviewed_pinless_refs"][0])),
        ("remove_exclusion",lambda r:next(p for p in r.findall("components/comp") if p.get("ref")==c["reviewed_pinless_refs"][0]).remove(
            next(v for p in r.findall("components/comp") if p.get("ref")==c["reviewed_pinless_refs"][0] for v in p.findall("property") if v.get("name")=="exclude_from_board"))),
    ):
        root=parse_kicad_xml(raw);change(root)
        try:inspect_pinned_reviewed_hierarchy(tostring(root,encoding="utf-8"))
        except ValueError as e:mutations.append({"control":label,"refused":True,"reason":str(e)})
        else:raise ValueError("Changed exact export accepted.")
    # Only actual volatile export path/date text may change.
    root=parse_kicad_xml(raw)
    root.find("design/source").text="/different/export/path"
    root.find("design/date").text="2000-01-01T00:00:00"
    _,repeat=inspect_pinned_reviewed_hierarchy(tostring(root,encoding="utf-8"))
    if repeat["normalized_export_sha256"]!=c["normalized_export_sha256"]:raise ValueError("Volatile metadata normalization differs.")
    return {"source":name,"default_refusal":default_refusal,"coverage":c,"mutations":mutations,
            "volatile_path_date_only_accepted":True,"all_component_instances_retained":len(t["component_instances"])==c["components"]}
def measure(s,f):
    return {"scope":"exact_pinned_two_source_opt_in_literal_topology_not_board_certification","rows":[attempt("Switches",s,sp,sx),attempt("Filter2",f,fp,fx)],
            "default_gate_changed":False,"source_certified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--switches",type=Path,required=True);p.add_argument("--filter2",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.switches,a.filter2),indent=2,allow_nan=False))
