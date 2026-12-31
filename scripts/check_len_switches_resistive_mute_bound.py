"""Datasheet-conditioned passive resistor screen, not a J109 model."""
import argparse,json,math
from pathlib import Path
import subprocess,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_switches_semiconductor_evidence import PDFS,checked
from scripts.check_len_switches_topology import measure as topology
from scripts.spice_decks import ac_responses
FREQS=(20,1000,20000)
SERIES=10000;UPPER=12.;LIMIT=1e-12
def expected(r1,r2):
    # Unloaded second stage, monotone nonnegative linear conductance case.
    branch=SERIES+r2
    parallel=1/(1/r1+1/branch)
    return parallel/(SERIES+parallel)*r2/(SERIES+r2)
def model(r1,r2):
    return f".netlist\nR1 in node1 {SERIES}\nR2 node1 node2 {SERIES}\nRshunt1 node1 0 {r1:.17g}\nRshunt2 node2 0 {r2:.17g}\n.end\n"
def measure(directory):
    t=topology(directory);checked(directory,{"J109-D.pdf":PDFS["J109-D.pdf"]})
    p=subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"J109-D.pdf"),"-"],text=True,stderr=subprocess.PIPE)
    if "VDS ≤ 0.1 V, VGS = 0" not in p or "J109              −              12" not in p:
        raise ValueError("Exact datasheet conditional resistance bound differs.")
    if any(c["shunt_resistance_ohm"]!=SERIES for c in t["channels"]):raise ValueError("Authored series resistance differs.")
    # The only selected resistance is the datasheet conditional maximum.
    # Reproduction uses ideal linear shunts; no semiconductor behavior inferred.
    decks={str(c["channel"]):model(UPPER,UPPER) for c in t["channels"]}
    # A wrong-resistance control, not a manufacturer parameter.
    decks["wrong_R"]=model(UPPER*10,UPPER)
    a=ac_responses(decks,FREQS,probes=("node2",));target=expected(UPPER,UPPER)
    rows=[]
    for k,v in a.items():
        err=float(np.max(abs(np.asarray(v)[:,0]-target)))
        rows.append({"case":k,"max_complex_error_v_per_unit":err,"pass":err<=LIMIT,
                     "actual_complex_v_per_unit":[[float(z.real),float(z.imag)] for z in np.asarray(v)[:,0]]})
    return {"scope":"conditional_linear_resistor_upper_screen_not_actual_JFET_mute_model",
        "datasheet_sha256":PDFS["J109-D.pdf"],"datasheet_test_condition":{"VGS_v":0,"VDS_max_v":.1,"on_resistance_max_ohm":UPPER},
        "series_ohm":SERIES,"explicit_shunt_ohm":UPPER,"frequencies_hz":FREQS,"output_gain_v_per_v":target,
        "output_gain_db":20*math.log10(target),"limit_v_per_unit":LIMIT,"rows":rows,
        "actual_JFET_transfer_qualified":False,"actual_mute_depth_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),indent=2,allow_nan=False))
