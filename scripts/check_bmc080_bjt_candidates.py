"""Original logical transistor roles versus exact candidate onsemi TO-92 pin tables."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

PRIOR="33512c723258ce77353ff01a90354451936348d45a1e8dbf11e857b11328d313"
HASHES={"2n3904-d.pdf":"3f2d1f4e520101033c9264d6022120e222a04443f08cf42b34566a25784ed245",
        "2n3906-d.pdf":"b2c28458ac75fd90559aaa1ee0a78abe09fddf3b3f21c586257d8d171200cfa5"}
PINS={"1":"E","2":"B","3":"C"}
GAINS={"2N3904":[[.1,40,None],[1.,70,None],[10.,100,300],[50.,60,None],[100.,30,None]],
       "2N3906":[[.1,60,None],[1.,80,None],[10.,100,300],[50.,60,None],[100.,30,None]]}


def validate_candidate_map(pins):
    if pins!=PINS:raise ValueError("Candidate numbered pin roles differ")
    return True


def measure(directory):
    raw=(ROOT/"database/source-revision-audits/bmc080-visible-connectivity-763.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Visible transistor review differs")
    logical=json.loads(raw)["BJT_logical_symbol_contacts"]
    if len(logical)!=4 or sum(x["type"]=="2N3904"for x in logical.values())!=3:
        raise ValueError("Original population differs")
    warnings={}
    for name,digest in HASHES.items():
        p=Path(directory)/name
        if p.is_symlink()or not p.is_file()or sha256(p.read_bytes()).hexdigest()!=digest:
            raise ValueError("Require exact manufacturer candidate document")
        a=subprocess.run(["pdftotext","-f","1","-l","1","-layout",str(p),"-"],check=True,text=True,capture_output=True)
        b=subprocess.run(["pdftotext","-f","2","-l","2","-layout",str(p),"-"],check=True,text=True,capture_output=True)
        first=" ".join(a.stdout.split()); second=" ".join(b.stdout.split())
        warnings[name]="Bad form bounding box"in a.stderr+b.stderr
        if name.startswith("2n3904"):
            for phrase in ("1: Emitter","2: Base","3: Collector","CASE 135AN","CASE 135AR"):
                if phrase not in first:raise ValueError("NPN candidate drawing differs")
            for phrase in ("IC = 0.1 mA, VCE = 1.0 V 40","IC = 1.0 mA, VCE = 1.0 V 70","IC = 10 mA, VCE = 1.0 V 100 300","IC = 50 mA, VCE = 1.0 V 60","IC = 100 mA, VCE = 1.0 V 30"):
                if phrase not in second:raise ValueError("NPN gain table differs")
        else:
            raw_first=" ".join(subprocess.check_output(["pdftotext","-f","1","-l","1","-raw",str(p),"-"],text=True).split())
            if "COLLECTOR 3 2 BASE 1 EMITTER" not in raw_first or "CASE 29" not in first:
                raise ValueError("PNP candidate drawing differs")
            for phrase in ("IC = 0.1 mAdc, VCE = 1.0 Vdc) hFE 60","IC = 1.0 mAdc, VCE = 1.0 Vdc) 80","IC = 10 mAdc, VCE = 1.0 Vdc) 100 300","IC = 50 mAdc, VCE = 1.0 Vdc) 60","IC = 100 mAdc, VCE = 1.0 Vdc) 30"):
                if phrase not in second:raise ValueError("PNP gain table differs")
    validate_candidate_map(PINS)
    assignment={key:{pin:row[role]for pin,role in PINS.items()}for key,row in logical.items()}
    return {"scope":"BMC080_onsemi_2N3904_2N3906_TO92_candidate_pins_and_documented_gain_conditions",
            "visible_review_sha256":PRIOR,"candidate_pdf_sha256":HASHES,"candidate_pin_roles":PINS,
            "source_logical_nodes_translated_to_candidate_numbers_only":assignment,
            "candidate_TO92_case":{"2N3904":["135AN","135AR"],"2N3906":["29 style 1"]},
            "candidate_hFE_table_columns":["collector_current_magnitude_mA","minimum","maximum_or_not_specified"],
            "candidate_hFE_table_at_VCE_magnitude_1V_25C":GAINS,
            "minimum_documented_gain_test_collector_current_a":.0001,
            "gain_below_100uA_and_other_VCE_not_inferred":True,
            "pdftotext_bounding_box_warning_observed":warnings,
            "native_PCB_footprint_and_fitted_manufacturer_qualified":False,
            "actual_current_control_transfer_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
