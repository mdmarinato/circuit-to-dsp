"""Reconcile manufacturer document pin functions, never infer unshown board pins."""
import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc053_visible_connectivity import OTA
TI={"1":"bias_A","2":"diode_A","3":"plus_A","4":"minus_A","5":"output_A","6":"negative_rail","7":"buffer_input_A","8":"buffer_output_A","9":"buffer_output_B","10":"buffer_input_B","11":"positive_rail","12":"output_B","13":"minus_B","14":"plus_B","15":"diode_B","16":"bias_B"}
NJR=dict(enumerate(("bias_A","diode_A","plus_A","minus_A","output_A","negative_rail","buffer_input_A","buffer_output_A","buffer_output_B","buffer_input_B","positive_rail","output_B","minus_B","plus_B","diode_B","bias_B"),1))
NJR={str(k):v for k,v in NJR.items()}
FILES={
    "lm13700-ti.pdf":("8b2239a8b97659008b7373e29cf4401cacc76c377b50a6d0c90ed52ecfc7acee","https://www.ti.com/lit/ds/symlink/lm13700.pdf","TI SNOSBW2F, 2015, p3"),
    "njm13700-njr.pdf":("66e84e2b9293ea652b55fe1c1da6fe9b675760e7beac94329f4763a643246243","https://media.digikey.com/pdf/Data%20Sheets/NJR%20PDFs/NJM13600%2C13700.pdf","New Japan Radio, 2003-03-19, p1; distributor-hosted manufacturer document")}
EXPECTED={"1":"pnp_P_collector","2":None,"3":"ota_P_plus","4":"ota_P_minus","5":"ota_P_out","6":"vn","11":"vp","12":"ota_N_out","13":"ota_N_minus","14":"ota_N_plus","15":None,"16":"pnp_N_collector"}
def measure(directory):
    documents=[]
    for name,(expected,url,edition)in FILES.items():
        actual=sha256((directory/name).read_bytes()).hexdigest()
        if actual!=expected:raise ValueError(f"{name}: source revision mismatch")
        documents.append({"name":name,"sha256":actual,"url":url,"edition":edition})
    rows=[{"pin":k,"TI_function":TI[k],"NJR_function":NJR[k],
           "visible_revision2_node":OTA.get(k),"drawing_state":"unshown"if k not in OTA else ("explicitly_open"if OTA[k]is None else "visible"),
           "candidate_role_agreement":TI[k]==NJR[k],"visible_node_agreement":OTA[k]==EXPECTED[k]if k in OTA else None}
           for k in map(str,range(1,17))]
    return {"scope":"BMC053_candidate_LM13700_NJM13700_numbered_functions_not_board_mapping","documents":documents,
            "rows":rows,"candidate_role_agreements":sum(q["candidate_role_agreement"]for q in rows),
            "visible_node_agreements":sum(q["visible_node_agreement"]is True for q in rows),
            "NJR_documented_packages":["NJM13700D DIP16","NJM13700M DMP16"],
            "drawing_symbol":"NJM13700N","actual_revision2_SMT_orderable_qualified":False,
            "unshown_buffer_pins_board_connectivity_qualified":False,"candidate_nonlinear_transfer_qualified":False,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
