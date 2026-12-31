"""Unloaded source divider and bounded family-typical detector DC equation.

The detector uses only the reviewed typical low-current graph. Interpolate
inside its measured graph-reading domain; neither diode physical model nor
a comparator/LED operating threshold is asserted. Capacitor is DC-open;
comparison input loading is explicitly omitted in this diagnostic.
"""
import argparse
import bisect
import json
import math
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_mixer2_topology import measure as source_review

GRAPH=ROOT/"database/source-revision-audits/len-mixer2-detector-evidence-261.json"
RDET=100000.
SERIES=(75000.,11000.,36000.,200.)
PROBES=("vref5","vref4","vreflo","vp#branch")
RAW=(-5.,0.,.25,.5,1.,2.,4.,6.,8.,10.,11.)
RAILS=(12,15)


def validate_graph(rows):
    currents=[v["current_a"] for v in rows]
    if len(rows)!=9 or currents!=sorted(set(currents)) or min(currents)<=0:
        raise ValueError("Unexpected bounded graph population.")
    for v in rows:
        a,b=v["graph_reading_interval_v"]
        if not a<v["typical_forward_v"]<b:raise ValueError("Graph reading interval invalid.")
    for k in ("lower","typical","upper"):
        values=[point_value(v,k) for v in rows]
        if not all(a<b for a,b in zip(values,values[1:])):raise ValueError("Graph not strictly increasing.")


def point_value(p,k):
    return p["typical_forward_v"] if k=="typical" else p["graph_reading_interval_v"][0 if k=="lower" else 1]


def interpolate(rows,current,k):
    q=[r["current_a"] for r in rows]
    if not q[0]<=current<=q[-1]:raise ValueError("Outside measured graph current.")
    if current==q[-1]:return point_value(rows[-1],k)
    j=bisect.bisect_right(q,current)-1
    t=math.log(current/q[j])/math.log(q[j+1]/q[j])
    return (1-t)*point_value(rows[j],k)+t*point_value(rows[j+1],k)


def solve(rows,raw,k):
    low,high=rows[0]["current_a"],rows[-1]["current_a"]
    def kv(i):return interpolate(rows,i,k)+RDET*i
    if not kv(low)<=raw<=kv(high):return None
    for _ in range(64):
        mid=(low+high)/2
        if kv(mid)<raw:low=mid
        else:high=mid
    i=(low+high)/2;vf=interpolate(rows,i,k)
    return {"current_a":i,"forward_v":vf,"detector_v":RDET*i,"kvl_error_v":abs(raw-vf-RDET*i)}


def worker(lines):
    import scripts.check_len_attenuverter_reference as common
    common.PROBES=PROBES
    return common.worker(lines,False)


def observe_divider(rail):
    lines=["Mixer2 original unloaded divider",f"VP vplus 0 {rail}","R24 vplus vref5 75k","R25 vref5 vref4 11k",
           "R26 vref4 vreflo 36k","R27 vreflo 0 200",".op",".end"]
    q=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--worker"],cwd=ROOT,input=json.dumps(lines),
                     text=True,capture_output=True,check=True,timeout=15)
    return json.loads(q.stdout)


def measure(directory):
    source=source_review(directory)
    if source["coverage"]["observed_contact_count"]!=226:raise ValueError("Source ledger differs.")
    graph=json.loads(GRAPH.read_text())["diode_family_typical_low_current_graph"];validate_graph(graph)
    divider=[]
    for rail in RAILS:
        expected=[rail*sum(SERIES[i+1:])/sum(SERIES) for i in range(3)]
        result=observe_divider(rail)
        row={"rail_v":rail,"expected_nodes_v":dict(zip(PROBES[:3],expected)),"observed":result}
        if result["status"]=="observed":
            error=max(abs(result["values"][name]-v) for name,v in zip(PROBES[:3],expected))
            row.update(max_node_error_v=error,pass_divider=error<=1e-9)
            thresholds=[]
            for name in PROBES[:3]:
                voltage=result["values"][name];current=voltage/RDET
                if not graph[0]["current_a"]<=current<=graph[-1]["current_a"]:
                    thresholds.append({"reference":name,"reference_v":voltage,"required_current_a":current,"status":"outside_graph"})
                else:
                    thresholds.append({"reference":name,"reference_v":voltage,"required_current_a":current,"status":"bounded_graph_equation",
                                       "raw_voltage_interval_v":[voltage+interpolate(graph,current,k) for k in ("lower","upper")]})
            row["reference_crossing_equations"]=thresholds
        divider.append(row)
    detector=[]
    for raw in RAW:
        parts={k:solve(graph,raw,k) for k in ("lower","typical","upper")}
        ok=all(v is not None for v in parts.values())
        detector.append({"raw_drive_v":raw,"status":"bounded_graph_equation" if ok else "outside_graph",
                         "solutions":parts if ok else None})
    return {"scope":"unloaded_reference_divider_actual_DC_and_bounded_family_typical_detector_equation_only",
            "source_resistors_ohm":SERIES,"detector_resistor_ohm":RDET,"graph_current_domain_a":[graph[0]["current_a"],graph[-1]["current_a"]],
            "divider":divider,"detector":detector,"interpolation":"linear voltage against log current, graph reading interval only",
            "actual_diode_qualified":False,"actual_comparator_threshold_qualified":False,"actual_indicator_qualified":False,
            "actual_power_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:print(json.dumps(worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory:print(json.dumps(measure(a.directory),indent=2,allow_nan=False))
    else:p.error("Require pinned source directory")
