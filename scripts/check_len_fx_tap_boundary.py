"""Conditional original D1/LED or jumper tap network, not actual ABE tap logic."""
import argparse,csv,io,itertools,json,subprocess,sys
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_fx_intake import pinned,export_xml
from scripts.check_len_fx_topology import review
from scripts import check_len_lfo_analog_threshold as worker
CTL=(1.,2.5,3.3,5.)
DROPS={"schematic_diode_forced_drop":.6,"BOM_optional_jumper":0.}
STATES={"pressed_ideal_short":0.,"released_forced_LED_2V":2.,"released_forced_LED_3_2V":3.2}
PROBES=("anode","button","i(vctl)")
LIMIT=1e-10
CK_URL="https://www.littelfuse.com/assetdocs/littelfuse-ck-pushbutton-d6-series-datasheet?assetguid=9a087f24-4da2-4dc6-bd59-1178b7641895"

def audit(directory):
    files=pinned(directory);xml,_=export_xml(files);review(xml);r=ET.fromstring(xml)
    bom={ref:x for x in csv.DictReader(io.StringIO(files["FX-BOM.csv"].decode()))for ref in x["Ref"].split()}
    if bom["D1"]["ManuPartNum"]!="1N4148-T50R"or bom["D1"]["Note"]!="Replace with jumper if LED is blue or white"or bom["SW2"]["ManuPartNum"]!="D6RLBUF1 LFS":
        raise ValueError("Original tap/optional jumper BOM differs")
    p={n.get("pin"):n.get("pinfunction")for net in r.findall("nets/net")for n in net.findall("node")if n.get("ref")=="SW2"}
    if p!={"1":"1_1","2":"2_2","3":"3_3","4":"4_4","5":"A_5","6":"K_6"}:raise ValueError("Original switch and LED terminal names differ")
    return p

def deck(v,d,led,wrong=False):
    return ["Original forced tap resistor and voltage-drop diagnostic",f"Vctl ctl 0 {v:.17g}",f"R4 ctl anode {2000 if wrong else 1000}",
            f"Vd1 anode button {d:.17g}",f"Vboundary button 0 {led:.17g}",".op",".end"]

def reference(v,d,led):
    if v<d+led:raise ValueError("Forced forward drops exceed applied boundary")
    return np.asarray((d+led,led,-(v-d-led)/1000))

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_len_fx_tap_boundary","--worker"],input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory):
    terminals=audit(directory);rows=[]
    for v,(variant,d),(state,led) in itertools.product(CTL,DROPS.items(),STATES.items()):
        base={"forced_CTL5_V":v,"documentary_variant":variant,"switch_or_LED_boundary":state,"forced_D1_drop_V":d,"forced_LED_or_button_V":led}
        if v<d+led:
            rows.append(dict(base,actual=None,independent=None,pass_=False,guard="forced_forward_drops_exceed_applied_boundary"));continue
        o=run(deck(v,d,led));want=reference(v,d,led);e=float(max(abs(np.asarray(o["values"])-want)))
        rows.append(dict(base,actual=o["values"],independent=want.tolist(),pass_=e<=LIMIT,guard=None,max_error=e))
    wrong=run(deck(5.,.6,2.,True));neg=float(max(abs(np.asarray(wrong["values"])-reference(5.,.6,2.))))
    if neg<=LIMIT or not all(x["pass_"]for x in rows if x["guard"]is None):raise ValueError("Tap resistor comparison or mutant failed")
    return {"scope":"conditional_original_tap_LED_diode_or_author_jumper_forced_drop_only","original_D1_part":"1N4148-T50R",
            "original_BOM_D1_note":"Replace with jumper if LED is blue or white","original_SW2_part":"D6RLBUF1 LFS",
            "original_switch_terminal_names":terminals,
            "primary_CK_datasheet_URL":CK_URL,"primary_web_ordering_code_BU_means_blue":True,"direct_datasheet_HTTP_status":403,
            "exact_installed_LED_color_and_jumper_verified":False,"probes":PROBES,"limit":LIMIT,"rows":rows,"cases":len(rows),
            "passes":sum(x["pass_"]for x in rows),"guard_refusals":sum(x["guard"]is not None for x in rows),"wrong_R4_times_two_max_difference":neg,
            "actual_diode_LED_IV_qualified":False,"actual_ABE_CTL5_drive_and_tap_logic_qualified":False,
            "source_changed":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory:print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require original directory")
