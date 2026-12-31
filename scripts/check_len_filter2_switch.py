"""Exact A24JP documented contact relationships and original custom pad declaration.

Manufacturer page A7 visually reviewed via official PDF browser rendering.
Local PDF requests returned 403; no PDF bytes or physical bridge certificate.
"""
import argparse,json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2dsp.native_hierarchy_source import _parse_native,_literal
from circuit2dsp.native_pcb_pair import _children,_field
from scripts.check_len_filter2_intake import pinned,export_xml
from scripts.check_len_filter2_topology import review
from circuit2vult.kicad import parse_kicad_xml

CONTACTS={"up":((2,3),(5,6)),"center":((2,3),(5,4)),"down":((2,1),(5,4))}
MODES={1:"LP",4:"BP",6:"HP"}
def selected(position,bridge=(3,5)):
    if position not in CONTACTS:raise ValueError("Unknown fixed switch position.")
    edges=list(CONTACTS[position])
    if bridge is not None:edges.append(bridge)
    seen={2}
    while True:
        old=set(seen)
        for a,b in edges:
            if a in seen or b in seen:seen.update((a,b))
        if old==seen:return [MODES[p] for p in sorted(MODES) if p in seen]

def measure(directory):
    files=pinned(directory);xml,diag=export_xml(files)
    if diag:raise ValueError("Original export differs.")
    ledger=review(xml)["ledger"];parts={x.get("ref"):x for x in parse_kicad_xml(xml).findall("components/comp")}
    board=_parse_native(files["Filter2.kicad_pcb"],"kicad_pcb");nets={int(x[1]):_literal(x[2]) for x in _children(board,"net")}
    expected={v["ref"]:v["contacts"] for v in ledger if v["ref"] in ("SW1","SW2")}
    rows=[]
    for f in _children(board,"footprint"):
        ref=_field(f,"Reference")
        if ref not in expected:continue
        fields={v.get("name"):v.text for v in parts[ref].findall("fields/field")}
        if fields.get("Manufacturer")!="NKK" or fields.get("ManufacturerPartNum")!="A24JP" or fields.get("Note")!="Pins 3 & 5 must be connected":
            raise ValueError("Exact original switch identity/bridge note differs.")
        if _literal(f[1])!="-lmp-misc:SW_SP3T_A24JP":raise ValueError("Exact switch footprint differs.")
        pads=[]
        for p in _children(f,"pad"):
            pin=_literal(p[1]);net,=_children(p,"net");at,=_children(p,"at");size,=_children(p,"size");layers,=_children(p,"layers")
            if nets[int(net[1])]!=_literal(net[2]) or nets[int(net[1])]!=expected[ref].get(pin):raise ValueError("Exact switch pad net differs.")
            pads.append({"literal_pad":pin,"type":p[2],"shape":p[3],"local_at":[float(v) for v in at[1:]],
                         "size_mm":[float(v) for v in size[1:]],"layers":[_literal(v) for v in layers[1:]],"net":nets[int(net[1])]})
        p3=[p for p in pads if p["literal_pad"]=="3"]
        if len(pads)!=7 or len(p3)!=3 or {p["literal_pad"] for p in pads}!={"1","2","3","4","6"}:raise ValueError("Original bridge-pad population differs.")
        if {(tuple(p["local_at"]),p["type"]) for p in p3}!={((-5.08,2.54),"thru_hole"),((0.,5.08),"thru_hole"),((-2.1082,3.8354,333.),"smd")}:
            raise ValueError("Original bridge-pad locations differ.")
        anchor=next(p for p in p3 if p["type"]=="smd")
        if anchor["shape"]!="custom" or anchor["size_mm"]!=[4.572,.4064] or anchor["layers"]!=["F.Cu"]:raise ValueError("Original bridge-pad copper declaration differs.")
        rows.append({"ref":ref,"original_note":fields["Note"],"literal_pad_assignments":pads,"physical_terminal_5_uses_repeated_pad3_declaration":True})
    if len(rows)!=2:raise ValueError("Exact switch population differs.")
    choices={p:selected(p) for p in CONTACTS}
    if choices!={"up":["HP"],"center":["BP"],"down":["LP"]}:raise ValueError("Documented fixed connection derivation differs.")
    without={p:selected(p,None) for p in CONTACTS}
    if without!={"up":[],"center":[],"down":["LP"]}:raise ValueError("Missing bridge control differs.")
    return {"scope":"documented_fixed_switch_states_and_literal_custom_pad_only","manufacturer":"NKK","part":"A24JP",
       "manufacturer_product_url":"https://www.nkkswitches.com/products/toggle-switches/a-series/a24jp",
       "manufacturer_datasheet_url":"https://www.nkkswitches.com/pdf/Atoggles.pdf","manufacturer_catalog_page":"A7",
       "pdf_page":4,"local_pdf_retrieval_status":"HTTP 403; official page visually reviewed via web rendering",
       "manufacturer_connected_terminal_pairs":CONTACTS,"external_bridge_required":[3,5],"derived_fixed_mode_if_bridge_present":choices,
       "missing_bridge_control":without,"wrong_bridge_control":{p:selected(p,(2,5)) for p in CONTACTS},
       "original_footprints":sorted(rows,key=lambda x:x["ref"]),"actual_bridge_copper_continuity_qualified":False,
       "dynamic_switch_qualified":False,"source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),indent=2,allow_nan=False))
