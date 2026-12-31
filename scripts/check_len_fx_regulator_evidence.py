"""Primary onsemi orderable part identity, not a solved power supply."""
import argparse,json,re,subprocess,sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_fx_topology import measure as topology
PDF_SHA="6d85d38e973bf5d79aa51e70a87c458864c5b83336e19776d63f58083c3ebe5d"
URL="https://www.onsemi.com/pdf/datasheet/mc7800-d.pdf"

def orderable_nominal(pdf):
    if sha256(pdf.read_bytes()).hexdigest()!=PDF_SHA:raise ValueError("Exact onsemi datasheet differs")
    s=subprocess.check_output(["pdftotext","-layout",str(pdf),"-"],text=True,stderr=subprocess.PIPE,timeout=30)
    vals={}
    for p in ("MC7805ACTG","MC7808CTG"):
        rows=re.findall(r'^\s*'+p+r'\s+(\d+\.\d+) V\s+.*TO[−-]220',s,re.M)
        if len(rows)!=1:raise ValueError("Exact orderable nominal output row differs")
        vals[p]=float(rows[0])
    if vals!={"MC7805ACTG":5.,"MC7808CTG":8.}:raise ValueError("Manufacturer nominal output identity differs")
    return vals

def measure(directory,pdf):
    r=topology(directory);vals=orderable_nominal(pdf)
    if r["supply_MPN"]!="MC7805ACTG"or r["original_BOM_supply_MPN"]!="MC7805ACTG"or r["external_supply_net"]!="+8V"or r["nominal_supply_symbol"]!="LM7808_TO220":
        raise ValueError("Original regulator documentary mismatch differs")
    return {"scope":"manufacturer_orderable_voltage_identity_conflict_no_regulator_substitution",
            "manufacturer_datasheet_URL":URL,"manufacturer_datasheet_sha256":PDF_SHA,
            "source_symbol":r["nominal_supply_symbol"],"source_BOM_MPN":r["original_BOM_supply_MPN"],"source_net":r["external_supply_net"],
            "manufacturer_orderable_nominal_output_V":vals,"literal_BOM_nominal_output_conflicts_with_source_net_and_description":True,
            "source_design_symbol_nominal_V":8.,"documentary_nameplate_delta_V":8.-vals[r["original_BOM_supply_MPN"]],
            "original_external_ABE_datasheet_URL":"https://www.tubesandmore.com/sites/default/files/associated_files/p-r-abe.pdf",
            "original_external_ABE_datasheet_HTTP_status":403,
            "distributor_listing_URL":"https://ftp.amplifiedparts.com/products/dsp-module-abe-accu-bell-effector-3-adjustable-effects",
            "distributor_stated_module_supply_range_V":[5.5,9.5],"distributor_range_is_not_primary_module_qualification":True,
            "source_installed_regulator_verified":False,"actual_regulation_and_module_load_qualified":False,
            "source_changed":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--pdf",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.pdf),sort_keys=True,separators=(",",":"),allow_nan=False))
