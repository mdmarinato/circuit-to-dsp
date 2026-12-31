"""Exact Mixer2 source replay after narrow pinless mechanical recognition."""
import argparse
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_mixer2_intake import pinned,measure as intake,export_xml
from circuit2vult.kicad_hierarchy import inspect_hierarchy_with_coverage


def controls(xml):
    rows=[]
    for name in ("removed_hardware_exclusion","wrong_hole_footprint","library_pin_added","net_on_pinless","unknown_hardware","duplicate_library"):
        r=ET.fromstring(xml)
        screw=r.find("components/comp[@ref='H1']")
        hole=r.find("components/comp[@ref='H2']")
        lib=r.find("libparts/libpart[@part='HW_Screw_M3x0.50x6']")
        if name=="removed_hardware_exclusion":screw.remove(screw.find("property[@name='exclude_from_board']"))
        elif name=="wrong_hole_footprint":hole.find("footprint").text="invented:plated"
        elif name=="library_pin_added":ET.SubElement(ET.SubElement(lib,"pins"),"pin",num="1")
        elif name=="net_on_pinless":ET.SubElement(r.find("nets/net"),"node",ref="H1",pin="1")
        elif name=="unknown_hardware":screw.find("libsource").set("part","Unknown_Hardware")
        else:r.find("libparts").append(ET.fromstring(ET.tostring(lib)))
        try:inspect_hierarchy_with_coverage(ET.tostring(r))
        except ValueError as e:rows.append({"control":name,"refused":True,"reason":str(e)})
        else:raise ValueError("Modified original unexpectedly accepted: "+name)
    return rows


def measure(directory):
    r=intake(directory);xml,_=export_xml(pinned(directory))
    if r["strict_schematic"]["status"]!="observed":raise ValueError("Reviewed mechanical source still refused.")
    if r["strict_board"]!={"status":"refused","reason":"Anonymous electrical board pad."}:
        raise ValueError("Original anonymous plated pad refusal not preserved.")
    return {"scope":"same_original_mixer2_narrow_pinless_coverage_review_only","source_sha256":r["source_sha256"],
            "coverage":r["strict_schematic"]["coverage"],"pinless_components":r["pinless_components"],
            "board_refusal":r["strict_board"],"anonymous_board_pads":r["anonymous_board_pads"],"negative_controls":controls(xml),
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))
