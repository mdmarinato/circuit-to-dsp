"""Source-bound typical static indicator compliance, not a diode model.

The source connects each TL072 indicator amplifier output through the
anti-parallel LED into its inverting input and 1 kΩ resistor to ground.
Ideal feedback would demand signed LED current Vsignal/R. Use only explicit
typical graph samples and interpolation inside their observed current range.
Compare required amplifier output with an ideal rail ceiling, never assume
real output swing or infer missing low-current/reverse/temperature behavior.
"""
import json
import math
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

AUDITS=ROOT/"database/source-revision-audits"
SIGNALS=(0.,.5,1.5,2.,3.,5.,8.,10.,11.,-.5,-1.5,-2.,-3.,-5.,-8.,-10.,-11.)
RAILS=(12,15)


def interpolate(points,current):
    if not math.isfinite(current) or current<points[0]["current_mA"] or current>points[-1]["current_mA"]:
        return None
    for p in points:
        if current==p["current_mA"]:
            return {"typical_v":p["typical_graph_v"],"interval_v":p["graphical_reading_interval_v"],"basis":"sampled_vector_graph"}
    for a,b in zip(points,points[1:]):
        if a["current_mA"]<current<b["current_mA"]:
            f=(current-a["current_mA"])/(b["current_mA"]-a["current_mA"])
            avg=lambda x,y:float(x+f*(y-x))
            return {"typical_v":avg(a["typical_graph_v"],b["typical_graph_v"]),
                    "interval_v":[avg(x,y) for x,y in zip(a["graphical_reading_interval_v"],b["graphical_reading_interval_v"])],
                    "basis":"interpolated_between_sampled_graph_points"}
    raise ValueError("Unordered chart points.")


def audit_source(ledger,curves):
    c={v["ref"]:v for v in ledger}
    if len(c)!=52 or (curves["green"]["anode_pin"],curves["green"]["cathode_pin"])!=(2,1) or (curves["yellow"]["anode_pin"],curves["yellow"]["cathode_pin"])!=(1,2):
        raise ValueError("Exact source or vendor polarity differs.")
    for side,out,minus,plus in ((1,"1","2","3"),(2,"7","6","5")):
        d,r,amp,j=c[f"D{side}"],c[f"R{20+side}"],c["U3"],c[f"J{4*side}"]
        if (r["value"]!="1K" or d["value"]!="LED_Bidi" or amp["value"]!="TL072"
                or d["contacts"]["2"]!=amp["contacts"][out]
                or not d["contacts"]["1"]==amp["contacts"][minus]==r["contacts"]["1"]
                or r["contacts"]["2"]!="GND" or j["contacts"]["T"]!=amp["contacts"][plus]
                or amp["contacts"]["8"]!="+12V" or amp["contacts"]["4"]!="-12V"):
            raise ValueError("Indicator feedback, current resistor or source pickup differs.")
    return 1000


def compliance(curves,resistance,signal,rail):
    if type(signal) not in (int,float) or not math.isfinite(signal) or rail not in RAILS or resistance!=1000:
        raise ValueError("Reviewed ideal static boundary differs.")
    current=abs(signal)*1000/resistance
    color="green" if signal>0 else "yellow" if signal<0 else None
    row={"ideal_signal_v":signal,"ideal_signed_current_mA":signal*1000/resistance,"color":color,
         "rail_v":rail,"actual_indicator_qualified":False}
    point=interpolate(curves[color]["sampled_points"],current) if color else None
    if point is None:
        row["status"]="outside_observed_forward_graph";return row
    req=abs(signal)+point["typical_v"]
    bounds=[abs(signal)+v for v in point["interval_v"]]
    status=("above_ideal_rail_ceiling" if bounds[0]>rail else
            "graph_interval_crosses_ideal_rail" if bounds[1]>=rail else
            "inside_ideal_rail_ceiling_not_real_swing")
    row.update(status=status,graph_basis=point["basis"],typical_required_output_v=math.copysign(req,signal),
               required_output_magnitude_interval_v=bounds)
    return row


def measure():
    ledger=json.loads((AUDITS/"len-adder-scope-207.json").read_text())["ledger"]
    curves=json.loads((AUDITS/"len-adder-led-curve-220.json").read_text())["curves"]
    resistance=audit_source(ledger,curves)
    rows=[compliance(curves,resistance,s,r) for r in RAILS for s in SIGNALS]
    return {"scope":"ideal_static_indicator_feedback_required_output_only","source_resistor_ohm":resistance,
            "signals_v":SIGNALS,"rails_v":RAILS,"declared_source_rail_v":12,"both_identical_source_indicator_branches":True,
            "cases":len(rows),"results":rows,"actual_LED_model_qualified":False,"real_opamp_swing_qualified":False,
            "whole_circuit_DSP_qualified":False,"original_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),indent=2,allow_nan=False))
