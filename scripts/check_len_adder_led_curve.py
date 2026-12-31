"""Read selected factual points from the exact Kingbright WP937GYW vector chart.

Document the typical 25 C graph and visible polarity; do not invent a vendor
SPICE model, reverse characteristic, capacitance-vs-voltage or tolerances.
The chart-stroke interval is graphical reading uncertainty, not device spread.
PyMuPDF is required only to reproduce this pinned PDF extraction.
"""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_adder_scope import LED_SHA,LED_URL

PLOTS={
 "green":{"x_grid":(1021,1022,1023,1024,1025),"y_grid":(1016,1017,1018,1019,1020),
          "frame":1026,"curve":(1040,1041,1042),"v_start":1.7,"currents":(2,5,10,15,20,24),
          "expected_width":.956,"expected_endpoints":(60.06,111.18),"anode":2,"cathode":1,"table_typical_v":2.2},
 "yellow":{"x_grid":(1140,1141,1142,1143,1144),"y_grid":(1135,1136,1137,1138,1139),
           "frame":1145,"curve":(1159,1160,1161),"v_start":1.5,"currents":(2,5,10,15,20,25,28),
           "expected_width":.956,"expected_endpoints":(70.26,119.46),"anode":1,"cathode":2,"table_typical_v":2.1},
}


def at_y(points,y):
    """Invert the observed monotonic polyline without extrapolation."""
    candidates=[]
    for a,b in zip(points,points[1:]):
        if a[1]>=y>=b[1] and a[1]!=b[1]:
            candidates.append(a[0]+(b[0]-a[0])*(a[1]-y)/(a[1]-b[1]))
    if not candidates or max(candidates)-min(candidates)>1e-6:
        raise ValueError("Outside plotted current domain or ambiguous curve.")
    return float(candidates[0])


def extract_plot(drawings,config):
    frame=drawings[config["frame"]];r=frame["rect"]
    xs=[r.x0]+[drawings[i]["rect"].x0 for i in config["x_grid"]]
    ys=[r.y1]+[drawings[i]["rect"].y0 for i in config["y_grid"]]
    if (len(xs)!=6 or len(ys)!=6 or not np.all(np.diff(xs)>0) or not np.all(np.diff(ys)<0)
            or abs(xs[-1]-r.x1)>.01 or abs(ys[-1]-r.y0)>.01):
        raise ValueError("Vector tick geometry differs.")
    points=[];width=None
    for i in config["curve"]:
        d=drawings[i]
        if d["type"]!="s" or tuple(d["color"])!=(0.,0.,0.) or abs(d["width"]-config["expected_width"])>.01:
            raise ValueError("Reviewed chart stroke differs.")
        width=d["width"]
        for seg in d["items"]:
            if seg[0]!="l":raise ValueError("Nonlinear drawing segment differs.")
            a,b=(tuple(p) for p in seg[1:])
            if points:
                if np.linalg.norm(np.asarray(points[-1])-a)>.01:raise ValueError("Discontinuous chart path.")
            else:points.append(a)
            points.append(b)
    if (not np.all(np.diff(np.asarray(points)[:,0])>0) or np.any(np.diff(np.asarray(points)[:,1])>.01)
            or abs(points[0][0]-config["expected_endpoints"][0])>.01 or abs(points[-1][0]-config["expected_endpoints"][1])>.01):
        raise ValueError("Reviewed monotone curve or endpoints differ.")
    volts=config["v_start"]+np.arange(6)*.2
    currents=np.arange(6)*10
    # Half curve stroke plus half axis stroke, in page points; propagate both
    # axes, not a claim about actual electrical part tolerance.
    margin=(width+frame["width"])/2
    results=[]
    for current in config["currents"]:
        y=float(np.interp(current,currents,ys))
        left=at_y(points,y+margin)-margin;right=at_y(points,y-margin)+margin
        if left<xs[0] or right>xs[-1]:raise ValueError("Reading uncertainty crosses graph domain.")
        v=float(np.interp(at_y(points,y),xs,volts))
        lo=float(np.interp(left,xs,volts));hi=float(np.interp(right,xs,volts))
        results.append({"current_mA":current,"typical_graph_v":round(v,3),
                        "graphical_reading_interval_v":[math.floor(lo*1000)/1000,math.ceil(hi*1000)/1000]})
    twenty=next(v for v in results if v["current_mA"]==20)
    if abs(twenty["typical_graph_v"]-config["table_typical_v"])>.1:
        raise ValueError("Typical chart and tabulated 20 mA value disagree.")
    return {"anode_pin":config["anode"],"cathode_pin":config["cathode"],
            "temperature_c":25,"axis_voltage_v":volts.tolist(),"axis_current_mA":currents.tolist(),
            "curve_stroke_pt":float(width),"axis_stroke_pt":float(frame["width"]),"reading_margin_pt":float(margin),
            "table_typical_v_at_20mA":config["table_typical_v"],"sampled_points":results,
            "graph_origin":"manufacturer PDF page 3 vector chart; polarity visually reviewed page 1"}


def extract(path):
    path=Path(path)
    if sha256(path.read_bytes()).hexdigest()!=LED_SHA:raise ValueError("Require exact reviewed Kingbright PDF.")
    import fitz
    with fitz.open(path) as doc:
        if len(doc)!=5:raise ValueError("Reviewed PDF pagination differs.")
        page=doc[2]
        if not all(word in page.get_text() for word in ("GREEN","YELLOW","Forward voltage")):
            raise ValueError("Reviewed chart labels differ.")
        drawings=page.get_drawings()
    return {"scope":"manufacturer_typical_forward_graph_selected_factual_points_only",
            "part":"WP937GYW","manufacturer":"Kingbright","url":LED_URL,"sha256":LED_SHA,
            "revision":"V.11B","graph_page":3,"polarity_page":1,
            "curves":{key:extract_plot(drawings,v) for key,v in PLOTS.items()},
            "vendor_spice_model_verified":False,"reverse_current_verified":False,
            "dynamic_capacitance_verified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--pdf",type=Path,required=True)
    print(json.dumps(extract(p.parse_args().pdf),indent=2,allow_nan=False))
