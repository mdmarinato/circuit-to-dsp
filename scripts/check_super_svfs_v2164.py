"""Exact Coolaudio V2164D/M primary document; bare BOM suffix unknown."""
import argparse,json,re,subprocess,sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_svfs_visual_boundary import measure as visual
DOC_SHA="e551dff1a9ab2df4bd01bebd4281108d1f3f7dbd12b8992bb5df65b2b4d5204c"
DOC_URL="https://cdn-media.empowertribe.com/de4869ca66144b87a4a6fe4c93882c9a/Datasheet_CA_V2164D-M.pdf"
PRODUCT="https://www.coolaudio.com/en/products/V2164M"
PINS={1:"MODE",2:"IIN1",3:"VC1",4:"IOUT1",5:"IOUT2",6:"VC2",7:"IIN2",8:"GND",9:"V-",10:"IIN3",11:"VC3",12:"IOUT3",13:"IOUT4",14:"VC4",15:"IIN4",16:"V+"}

def parse_pin_table(text):
    out={}
    for line in text.splitlines():
        m=re.match(r"^\s*(\d+)\s+(\S+)\s+.+?\s{2,}(\d+)\s+(\S+)\s+.+$",line)
        if m and 1<=int(m[1])<=8 and 9<=int(m[3])<=16:
            for n,s in ((int(m[1]),m[2]),(int(m[3]),m[4])):
                if n in out:raise ValueError("Duplicate manufacturer pin")
                out[n]=s
    if out!=PINS:raise ValueError("Manufacturer pin table differs")
    return out

def page(path,a,b):
    return subprocess.check_output(["pdftotext","-layout","-f",str(a),"-l",str(b),str(path),"-"],text=True,timeout=30)

def measure(directory,doc):
    v=visual(directory)
    if v["BOM_IC_orderables"]["U3"]!="V2164":raise ValueError("Original V2164 BOM differs")
    if doc.is_symlink()or not doc.is_file()or sha256(doc.read_bytes()).hexdigest()!=DOC_SHA:raise ValueError("Exact manufacturer PDF differs")
    p=page(doc,2,2);pins=parse_pin_table(p);e=page(doc,3,3);app=page(doc,8,8)
    if not all(re.search(pattern,e)for pattern in (r"Output Compliance.*±0\.1",r"Input Impedance.*5\s+kΩ",r"Gain Constant.*-33\s+mV/dB",r"Maximum Attenuation.*-100",r"Maximum Gain.*\+20",r"After 60 seconds operation")):
        raise ValueError("Manufacturer electrical table differs")
    if not all(s in app for s in ("Open Class AB","560 pF","500 Ω","30 k Ω","virtual ground")):raise ValueError("Manufacturer application description differs")
    try:parse_pin_table(p.replace("IIN1","IOUT1",1))
    except ValueError:neg=True
    else:raise ValueError("Different manufacturer pin role escaped")
    return {"scope":"original_BOM_V2164_family_primary_document_and_visible_source_comparison_not_native_mapping",
            "source_BOM_orderable":"V2164","source_manufacturer_or_suffix_not_stated":True,
            "official_product_url":PRODUCT,"datasheet_url":DOC_URL,"datasheet_sha256":DOC_SHA,"document_family":"Coolaudio V2164D/M","document_version":"2.0",
            "manufacturer_pin_roles":pins,"source_native_numbered_pin_mapping_qualified":False,
            "manufacturer_nominal_control_scale_V_per_dB":-.033,"nominal_control_scale_warmup_seconds":60,
            "manufacturer_nominal_control_input_impedance_ohm":5000,"manufacturer_gain_range_dB":[-100,20],
            "manufacturer_output_compliance_abs_V":.1,"manufacturer_supply_abs_range_V":[4,18],
            "manufacturer_default_electrical_table_supply_V":15,"source_visual_supply_V":12,
            "manufacturer_stability_RC":{"R_ohm":500,"C_F":560e-12},
            "source_visual_stability_RC":{"R_ohm":510,"C_F":560e-12},
            "manufacturer_MODE_open_class":"AB","source_visual_MODE_unconnected":v["U3_MODE_visually_unconnected"],
            "actual_mode_pin_state_and_chip_model_qualified":False,"wrong_pin_role_control_refused":neg,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--datasheet",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.datasheet),sort_keys=True,separators=(",",":"),allow_nan=False))
