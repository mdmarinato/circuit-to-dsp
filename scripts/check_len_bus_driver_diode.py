"""Official MBR150RLG diode evidence, exact forward graph reading only.

No low-current extrapolation, substitute SPICE diode, or board assembly
claim. The 25 C forward curve is typical, other grades/temperatures and
reverse capacitance are not characterized by these observations.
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
from scripts.check_len_bus_driver_intake import pinned
from circuit2vult.kicad import parse_kicad_xml
from circuit2dsp.native_pcb_pair import _children,_field
from circuit2dsp.native_hierarchy_source import _parse_native,_literal

PDF_SHA="a45f34980dfa177514accef9bcf37849079b1c5e502ae2520266a850168a02a1"
PDF_URL="https://www.onsemi.com/download/data-sheet/pdf/mbr150-d.pdf"
MODEL_INDEX_URL="https://www.onsemi.com/design/technical-documentation?rpn=MBR150&type=models"
# Visually checked Figure 1 ticks; read only the labeled gridlines.
TICKS=((.02,63),(.03,62),(.05,65),(.07,44),(.1,68),(.2,76),(.3,72),(.5,71),(.7,73),(1.,69),(2.,40),(3.,36))
CURVE=174
X0=87.87399291992188
X1=293.15899658203125
Y_TOL=1.0
X_TOL=1.0


def intersection(items,y):
    xs=[]
    for item in items:
        if item[0]!="l":raise ValueError("Unexpected curve segment.")
        a,b=item[1:]
        if min(a.y,b.y)<=y<=max(a.y,b.y) and a.y!=b.y:
            xs.append(a.x+(b.x-a.x)*(y-a.y)/(b.y-a.y))
    if not xs or max(xs)-min(xs)>.02:raise ValueError("Ambiguous curve/grid intersection.")
    return sum(xs)/len(xs)


def forward_graph(pdf):
    import fitz
    if sha256(Path(pdf).read_bytes()).hexdigest()!=PDF_SHA:raise ValueError("Require exact reviewed official PDF.")
    with fitz.open(pdf) as doc:
        p=doc[1];draw=p.get_drawings()
        if "Typical Forward Voltage" not in p.get_text() or "25" not in p.get_text():raise ValueError("Reviewed graph labels not found.")
        d=draw[CURVE];items=d["items"]
        if len(items)!=256 or abs(d["width"]-1.417)>.002 or abs(d["rect"].x1-291.742)>.01:
            raise ValueError("Reviewed 25 C path identity differs.")
        x_to_v=lambda x:.2+(x-X0)*1.4/(X1-X0)
        rows=[]
        for current,index in TICKS:
            g=draw[index];r=g["rect"]
            if abs(r.x0-X0)>.01 or abs(r.x1-X1)>.01 or abs(r.y0-r.y1)>.001:
                raise ValueError("Reviewed current grid identity differs.")
            y=r.y0;x=intersection(items,y)
            xlo=min(intersection(items,y-Y_TOL),intersection(items,y+Y_TOL))-X_TOL
            xhi=max(intersection(items,y-Y_TOL),intersection(items,y+Y_TOL))+X_TOL
            rows.append({"typical_current_a":current,"typical_forward_v":x_to_v(x),
                         "graph_reading_interval_v":[x_to_v(xlo),x_to_v(xhi)],"grid_y_pt":y})
        return rows


def board_and_symbol(directory):
    files=pinned(directory);source=files["Bus-Driver.kicad_sch"]
    with TemporaryDirectory() as tmp:
        p=Path(tmp);name="Bus-Driver.kicad_sch";(p/name).write_bytes(source)
        env=dict(os.environ)
        for k in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            q=p/k;q.mkdir();env[k]=str(q)
        proc=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o","fresh.xml",name],
                            cwd=p,env=env,capture_output=True,check=True,timeout=60)
        if proc.stdout.strip() or proc.stderr.strip() or (p/name).read_bytes()!=source:raise ValueError("Original export not unchanged.")
        xml=parse_kicad_xml((p/"fresh.xml").read_bytes())
    lib,=[a for a in xml.findall("libparts/libpart") if a.get("part")=="MBR150"]
    pins={v.get("num"):v.get("name") for v in lib.findall("pins/pin")}
    if pins!={"1":"K","2":"A"}:raise ValueError("Source polarity differs.")
    contacts={(n.get("ref"),n.get("pin")):net.get("name") for net in xml.findall("nets/net") for n in net.findall("node")}
    parts={v.get("ref"):v for v in xml.findall("components/comp")}
    board=_parse_native(files["Bus-Driver.kicad_pcb"],"kicad_pcb")
    rows=[]
    for name in ("D1","D2"):
        part=parts[name]
        model=next(f.text for f in part.findall("fields/field") if f.get("name")=="ManufacturerPartNum")
        if model!="MBR150RLG":raise ValueError("Source part differs.")
        f,=[v for v in _children(board,"footprint") if _field(v,"Reference")==name]
        numbered={_literal(v[1]):{"shape":v[3],"net":_literal(_children(v,"net")[0][2])} for v in _children(f,"pad")}
        if set(numbered)!={"1","2"} or numbered["1"]["shape"]!="rect":raise ValueError("Original numbered pads differ.")
        rows.append({"reference":name,"manufacturer_part":model,"schematic_contacts":{k:contacts[name,k] for k in ("1","2")},
                     "board_pads":numbered,"physical_assembly_verified":False})
    return pins,rows


def measure(directory,pdf,html):
    pins,board=board_and_symbol(directory);graph=forward_graph(pdf)
    snapshot=Path(html).read_bytes()
    if b"MBR150" not in snapshot:raise ValueError("Require observed manufacturer index snapshot.")
    return {"scope":"official_MBR150RLG_polarity_and_typical_forward_graph_only","pdf_url":PDF_URL,"pdf_sha256":PDF_SHA,
            "datasheet_revision":"MBR150/D June 2025 Rev. 9","manufacturer_model_index_url":MODEL_INDEX_URL,
            "manufacturer_index_snapshot_sha256":sha256(snapshot).hexdigest(),
            "exact_vendor_electrical_model_obtained":False,"index_observation":"static filtered document index, no exact model document retrieved; not proof of nonexistence",
            "datasheet_style1_pin_functions":{"1":"cathode_band","2":"anode"},"original_symbol_pin_functions":pins,
            "board":board,"forward_max_pulse_v_at_a":[[.1,.55],[1.,.75],[3.,1.]],
            "typical_graph_temperature_c":25,"typical_graph_observations":graph,
            "minimum_labeled_graph_current_a":.02,"below_minimum_graph_extrapolated":False,
            "interval_scope":"graph reading uncertainty only, not device tolerance","actual_diode_model_qualified":False,
            "actual_power_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--pdf",type=Path,required=True);p.add_argument("--index",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.pdf,a.index),indent=2,allow_nan=False))
