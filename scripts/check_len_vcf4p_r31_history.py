"""Exact upstream R31 revision evidence and isolated historical resistor comparator."""
import argparse,csv,json,sys
from hashlib import sha1,sha256
from io import StringIO
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vcf4p_intake import pinned,export_xml,REVISION,GIT_HASHES
from scripts.check_len_vcf4p_control import deck,reference,run,EXPO_RANGE,Q_RANGE,VLIMIT,ILIMIT
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA,TL072_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from circuit2dsp.native_hierarchy_source import _parse_native
from circuit2dsp.native_pcb_pair import _children,_field

CHANGE="c8e5acbb14fe52fd78cfb99738d86c90d62429c7"
PARENT="22d178ad106179ef6ca16b77531bec2345b0a766"
OLD={
 "VCF-4P.kicad_sch":("eb7c190787fb2f1e723d7b5475e35266c774df40b691df88cec19b286a132efa","1f50f108734cf836c539e99fcb61329c85149b3f"),
 "PanelPower.kicad_sch":("4e6731241e75d4fe234e79384b7deaad89c5c4aa1c2c832c3aad39ad19ef8694","57f6b75f0bc85c64d0a02f88cd30bfba519c3173"),
 "VCF-4P-BOM.csv":("4c71b10a5aa32eff9963ad3658382e9cb2f6ed3dc8208b25ebf8065623f755bc","0a03a13b4fb747e6ca29285851c4f597dfbb7fac"),
 "VCF-4P.kicad_pcb":("67853889694d458bcede28ded910cfb33d04cf3860b10be3d7d5ac5a57582770","4bd6a716409d4b84f35d982d958e6450614f9bce")}


def r31(files,expected):
    xml,_=export_xml(files);r=ET.fromstring(xml)
    comp=next(x for x in r.findall("components/comp") if x.get("ref")=="R31")
    pins={c.get("pin"):n.get("name")for n in r.findall("nets/net")for c in n.findall("node")if c.get("ref")=="R31"}
    bom=next(x for x in csv.DictReader(StringIO(files["VCF-4P-BOM.csv"].decode("utf-8-sig")))if x["Ref"]=="R31")
    board=_parse_native(files["VCF-4P.kicad_pcb"],"kicad_pcb")
    fp=next(f for f in _children(board,"footprint") if _field(f,"Reference")=="R31")
    values=[comp.findtext("value"),bom["Value"],_field(fp,"Value")]
    if values!=[expected]*3 or pins!={"1":"CV-FREQ-BUF","2":"Net-(R31-Pad2)"}:
        raise ValueError("Historical exact resistor source evidence differs.")
    return {"schematic_value":values[0],"BOM_value":values[1],"PCB_value":values[2],"source_contacts":pins,
            "BOM_part_code":bom["ManuPartNum"]}


def measure(directory,tl074,tl072):
    files=pinned(directory);old={}
    for n,(h,g) in OLD.items():
        p=directory/"R31-historical"/n;b=p.read_bytes()
        if p.is_symlink() or sha256(b).hexdigest()!=h or sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=g:
            raise ValueError("Exact historical source differs.")
        old[n]=b
    commit=json.loads((directory/"R31-upstream-commit.json").read_bytes())
    relation=json.loads((directory/"R31-ancestor-compare.json").read_bytes())
    if commit["sha"]!=CHANGE or [v["sha"]for v in commit["parents"]]!=[PARENT] or "better frequency CV tracking" not in commit["commit"]["message"]:
        raise ValueError("Upstream historical change differs.")
    if relation["merge_base_commit"]["sha"]!=CHANGE or relation["status"]!="ahead" or relation["behind_by"]!=0:
        raise ValueError("Pinned ancestry unverified.")
    post={Path(v["filename"]).name:v["sha"]for v in commit["files"]if v["filename"].startswith("modules/VCF-4P/")}
    if any(post[n]!=GIT_HASHES[n] for n in OLD):raise ValueError("Current pinned assets differ from historical revised assets.")
    previous=r31(old,"47K");current=r31(files,"33K")
    prior=json.loads((ROOT/"database/source-revision-audits/len-vcf4p-control-528.json").read_text())
    m74=translate_linear_poly(model_bytes(tl074,TL074_SHA));m72=translate_linear_poly(model_bytes(tl072,TL072_SHA));rows=[]
    for row in prior["rows"]:
        case,rs,temp=row["control_case"],row["source_ohm"],row["conditional_tempco_ohm"]
        source=deck(m74,m72,case,rs,temp)
        oldsource=[x.replace("R31 freqbuf trim10 33000","R31 freqbuf trim10 47000")for x in source]
        if sum(a!=b for a,b in zip(source,oldsource))!=1:raise ValueError("Historical resistor comparison seam differs.")
        now=np.asarray(run(source));historic=np.asarray(run(oldsource));want=np.asarray(reference(case,rs,temp))
        older=want.copy();older[2]=want[0]*temp/(47000+case[5]*10000+temp)
        if not np.allclose(now,row["actual"],atol=1e-9,rtol=0):raise ValueError("Current control receipt does not repeat.")
        err=abs(historic-older);ratio=float(abs(now[2]/historic[2]))
        eligible=lambda a:bool(EXPO_RANGE[0]<=a[2]<=EXPO_RANGE[1] and Q_RANGE[0]<=a[4]<=Q_RANGE[1])
        rows.append({"control_case":case,"source_ohm":rs,"conditional_tempco_ohm":temp,
                     "current_33K_actual":now.tolist(),"historical_47K_actual":historic.tolist(),"historical_47K_ideal":older.tolist(),
                     "current_to_historical_expo_magnitude_ratio":ratio,"historical_max_voltage_error_V":float(max(err[:-1])),
                     "historical_Q_current_error_A":float(err[-1]),"historical_linear_reference_pass":bool(max(err[:-1])<=VLIMIT and err[-1]<=ILIMIT),
                     "current_port_range_eligible":eligible(now),"historical_port_range_eligible":eligible(historic)})
    return {"scope":"source_backed_R31_revision_isolated_historical_resistor_comparison",
            "author_change_url":"https://github.com/Len42/Synth/commit/"+CHANGE,"author_change":CHANGE,"parent":PARENT,"pinned_revision":REVISION,
            "pinned_ancestor_verified":True,"commits_ahead":relation["ahead_by"],"author_reason":"Better frequency CV tracking",
            "historical_exact_assets":OLD,"historical_source_R31":previous,"current_source_R31":current,
            "same_current_source_control_deck_except_R31":True,"not_full_historical_board_reconstruction":True,
            "rows":rows,"historical_linear_passes":sum(v["historical_linear_reference_pass"]for v in rows),
            "current_eligible":sum(v["current_port_range_eligible"]for v in rows),"historical_eligible":sum(v["historical_port_range_eligible"]for v in rows),
            "expo_magnitude_ratio_min_max":[min(v["current_to_historical_expo_magnitude_ratio"]for v in rows),max(v["current_to_historical_expo_magnitude_ratio"]for v in rows)],
            "installed_R31_verified":False,"actual_octave_tracking_measured":False,"original_input_bias_refusal_unchanged":True,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("directory","tl074","tl072"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074,a.tl072),sort_keys=True,separators=(",",":"),allow_nan=False))
