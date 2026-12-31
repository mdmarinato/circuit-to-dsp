"""Manually reviewed exact SVFs PDF role labels; explicit BOM conflict/no guessed pins."""
import argparse,csv,io,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_svfs_intake import pinned,HASHES
# Visible unit labels from the exact author PDF pages 1/2, not inferred
# physical pin numbers or missing designators.
CHANNELS={
"A":{"page":1,"CV_control_units":["U1.1","U1.2"],"CV_diodes":["D6","D8"],
     "signal_path_units":["U5.2","U5.1","U3.1","U5.4","U3.2","U5.3"],
     "raw_outputs":["HPOA","BPOA","LPOA"],"jack_labels":["HPA","BPA","LPA"],"LED_unit":"U2.1","LED_diodes":["D10","D12"]},
"B":{"page":2,"CV_control_units":["U4.4","U4.3"],"CV_diodes":["D5","D7"],
     "signal_path_units":["U6.3","U6.4","U3.4","U6.1","U3.3","U6.2"],
     "raw_outputs":["HPOB","BPOB","LPOB"],"jack_labels":["HPB","BPB","LPB"],"LED_unit":"U2.2","LED_diodes":["D9","D11"]}}
VISIBLE_POWER_UNITS={"page1":["U3.5","U5","U2","U1"],"page2":["U6"]}
VALUES={"input_and_summing_visible_resistors_ohm":100000,"raw_to_panel_each_ohm":1000,
        "VCA_input_each_series_ohm":30000,"VCA_input_parallel_cap_F":10e-12,
        "VCA_input_shunt_series_ohm":510,"VCA_input_shunt_series_cap_F":560e-12,
        "integrator_feedback_cap_F":220e-12,"resonance_fixed_feedback_ohm":1000000,
        "resonance_wiper_return_ohm":10000,"resonance_zener_value_V":4.7,
        "CV_feedback_ohm":30000,"CV_feedback_tolerance_fraction":.001}
def compare_bom(raw):
    rows=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    bom={ref.strip():row["Comment"]for row in rows for ref in row["Designator"].split(",")}
    want={"U1":"TL074PW","U2":"TL072D","U3":"V2164","U4":"TL074PW","U5":"TL074PW"}
    if {k:v for k,v in bom.items()if k.startswith("U")}!=want:raise ValueError("Original IC BOM differs; no designator repair or chip substitution")
    visible={v.split(".")[0]for c in CHANNELS.values()for v in [*c["CV_control_units"],*c["signal_path_units"],c["LED_unit"]]}
    visible.update(v.split(".")[0]for group in VISIBLE_POWER_UNITS.values()for v in group)
    return want,sorted(visible),sorted(visible-want.keys())

def measure(directory):
    f=pinned(directory);raw=f["jlcpcb/SVFs_2164_2021_REV3_JLCBOM.csv"];bom,visible,missing=compare_bom(raw)
    if missing!=["U6"]:raise ValueError("Expected original visual/BOM discrepancy not preserved")
    negatives=[]
    for name,data in (("different_chip_family",raw.replace(b"V2164,",b"SSI2164,",1)),
                      ("renamed_BOM_unit",raw.replace(b"U1, U4, U5",b"U1, U4, U6",1))):
        try:compare_bom(data)
        except ValueError as e:negatives.append({"control":name,"reason":str(e)})
        else:raise ValueError("Altered source control escaped")
    return {"scope":"manual_visible_original_PDF_roles_vs_exact_BOM_not_native_netlist",
            "source_pdf_sha256":HASHES["SVFs_REV3_SCHEMATIC.pdf"],"source_BOM_sha256":HASHES["jlcpcb/SVFs_2164_2021_REV3_JLCBOM.csv"],
            "visible_channels":CHANNELS,"visible_power_units":VISIBLE_POWER_UNITS,"visible_topology_values":VALUES,
            "visible_IC_reference_names":visible,"BOM_IC_orderables":bom,"PDF_IC_refs_absent_from_BOM":missing,
            "U3_MODE_visually_unconnected":True,"unshown_resistor_capacitor_and_pin_numbers_not_invented":True,
            "native_graph_and_BOM_revision_equivalence_qualified":False,"negative_controls":negatives,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
