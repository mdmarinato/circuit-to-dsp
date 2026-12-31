"""Pinned diode/LED source and typical graph readings, not device models."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_mixer2_intake import pinned,export_xml
from circuit2vult.kicad import parse_kicad_xml
from circuit2dsp.native_hierarchy_source import _parse_native,_literal
from circuit2dsp.native_pcb_pair import _children,_field

DIODE_SHA="6d11482db69bc6a7f3fb7418f35c5eee4d14aed0d75c472f7f944cb5fa7902a7"
LED_SHA="ff122b836dfe7eb645c4803b80213e0299d43f4b8e7a4ff40372a91ed72e4891"
DIODE_URL="https://www.onsemi.com/download/data-sheet/pdf/1n914-d.pdf"
LED_URL="https://www.kingbrightusa.com/images/catalog/SPEC/WP59SURKCGKW.pdf"
DIODE_UA=(1,2,3,5,10,20,30,50,100)
LED_MA=(2,3,5,10,15,20,25,29)


def file_identity(path,expected):
    if sha256(Path(path).read_bytes()).hexdigest()!=expected:raise ValueError("Require exact reviewed manufacturer PDF.")


def close(a,b,tol=.02):
    return abs(a-b)<=tol


def diode_graph(path):
    """Family-typical Figure 3, 25 C, log current axis 1..100 uA."""
    import fitz
    file_identity(path,DIODE_SHA)
    with fitz.open(path) as doc:
        p=doc[2];draw=p.get_drawings();curve=draw[92]
        if len(curve["items"])!=1 or curve["items"][0][0]!="l" or not close(curve["width"],1.417):
            raise ValueError("Reviewed forward curve identity differs.")
        a,b=curve["items"][0][1:];top=draw[90]["rect"];bottom=draw[88]["rect"]
        if not (close(a.x,top.x0) and close(b.x,top.x1) and close(top.y0,296.277) and close(bottom.y0,411.931)):
            raise ValueError("Reviewed figure axes differ.")
        def volt_at_x(x):
            y=a.y+(b.y-a.y)*(x-a.x)/(b.x-a.x)
            return .25+.30*(bottom.y0-y)/(bottom.y0-top.y0)
        rows=[]
        for u in DIODE_UA:
            x=a.x+(b.x-a.x)*math.log10(u)/2
            # 1pt uncertainty around the curve, clipped only to plotted domain.
            lo=max(a.x,x-1);hi=min(b.x,x+1)
            dv=.30/(bottom.y0-top.y0)
            v=volt_at_x(x)
            rows.append({"current_a":u*1e-6,"typical_forward_v":v,
                         "graph_reading_interval_v":[min(volt_at_x(lo),v)-dv,max(volt_at_x(hi),v)+dv]})
        return rows


def curve_intersection(items,y):
    xs=[]
    for z in items:
        if z[0]!="l":raise ValueError("Reviewed curve is not solely vector line segments.")
        a,b=z[1:]
        if min(a.y,b.y)<=y<=max(a.y,b.y) and a.y!=b.y:
            xs.append(a.x+(b.x-a.x)*(y-a.y)/(b.y-a.y))
    if not xs or max(xs)-min(xs)>.02:raise ValueError("Ambiguous curve intersection.")
    return sum(xs)/len(xs)


def led_graph(path):
    """Per-die typical forward curve at 25 C; graph intervals, not tolerance."""
    import fitz
    file_identity(path,LED_SHA)
    rows={}
    with fitz.open(path) as doc:
        p=doc[2];d=p.get_drawings()
        for color,box,curve,count in (("red",1079,1094,13),("green",1197,1212,12)):
            bounds=d[box]["rect"];c=d[curve];items=c["items"]
            if len(items)!=count or not close(c["width"],.956) or not close(bounds.width,96.06) or not close(bounds.height,89.34):
                raise ValueError("Reviewed LED curve or axes differ.")
            voltage=lambda x:1.5+(x-bounds.x0)/bounds.width
            rs=[]
            for ma in LED_MA:
                y=bounds.y1-bounds.height*ma/50
                x=curve_intersection(items,y)
                xs=[curve_intersection(items,y-.6),curve_intersection(items,y+.6)]
                rs.append({"current_a":ma*.001,"typical_forward_v":voltage(x),
                           "graph_reading_interval_v":[voltage(min(xs)-.6),voltage(max(xs)+.6)]})
            rows[color]=rs
    return rows


def source_polarity(directory):
    files=pinned(directory);xml,diag=export_xml(files)
    if diag:raise ValueError("Original source emitted diagnostic.")
    root=parse_kicad_xml(xml)
    libs={}
    for part,pins in (("1N4148",{"1":"K","2":"A"}),("LED_Dual_5mm_Red_Green_ACA",{"1":"A1","2":"K","3":"A2"})):
        lib,=[v for v in root.findall("libparts/libpart") if v.get("part")==part]
        current={p.get("num"):p.get("name") for p in lib.findall("pins/pin")}
        if current!=pins:raise ValueError("Reviewed source polarity differs.")
        libs[part]=current
    contacts={(n.get("ref"),n.get("pin")):net.get("name") for net in root.findall("nets/net") for n in net.findall("node")}
    parts={v.get("ref"):v for v in root.findall("components/comp")}
    board=_parse_native(files["Mixer2.kicad_pcb"],"kicad_pcb")
    rows=[]
    for name in ("D1","D2","D3","D4","D5","D6"):
        p=parts[name];part=next(v.text for v in p.findall("fields/field") if v.get("name")=="ManufacturerPartNum")
        is_led=name in ("D1","D2")
        if part!=("WP59SURKCGKW" if is_led else "1N4148-T50R"):raise ValueError("Pinned source part differs.")
        f,=[v for v in _children(board,"footprint") if _field(v,"Reference")==name]
        pads={_literal(v[1]):{"shape":v[3],"net":_literal(_children(v,"net")[0][2])} for v in _children(f,"pad")}
        expected={"1","2","3"} if is_led else {"1","2"}
        if set(pads)!=expected or pads["1"]["shape"]!="rect":raise ValueError("Reviewed numbered pads differ.")
        rows.append({"reference":name,"manufacturer_part":part,"source_contacts":{k:contacts[name,k] for k in sorted(expected)},
                     "board_numbered_pads":pads,"physical_assembly_verified":False})
    return libs,rows


def measure(directory,diode,led):
    libs,rows=source_polarity(directory)
    return {"scope":"official_detector_and_indicator_typical_graph_readings_only",
            "diode_part":"1N4148-T50R","diode_url":DIODE_URL,"diode_sha256":DIODE_SHA,
            "led_part":"WP59SURKCGKW","led_url":LED_URL,"led_sha256":LED_SHA,
            "led_revision":"V20A 03/25/2025","manufacturer_LED_pin_functions":{"1":"red_anode","2":"common_cathode","3":"green_anode"},
            "source_symbol_pin_functions":libs,"original_numbered_pad_observations":rows,
            "diode_family_typical_low_current_graph":diode_graph(diode),"diode_forward_max_v_at_10mA":1.0,
            "diode_capacitance_max_F_at_zero_reverse_1MHz":4e-12,
            "led_typical_forward_graph":led_graph(led),"led_forward_typical_v_at_20mA":{"red":1.95,"green":2.1},
            "led_forward_max_v_at_20mA":{"red":2.5,"green":2.5},
            "typical_graph_temperature_c":25,"interval_scope":"graph reading uncertainty only, not production tolerance",
            "outside_graph_extrapolated":False,"exact_vendor_electrical_models_obtained":False,
            "actual_detector_qualified":False,"actual_indicator_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--diode",type=Path,required=True);p.add_argument("--led",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.diode,a.led),indent=2,allow_nan=False))
