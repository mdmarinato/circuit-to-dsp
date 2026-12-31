"""Pinned exact semiconductor ordering/pin and board-pad evidence, not a model."""
import argparse,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_wavefolder_bjt_evidence import checked
from scripts.check_len_switches_intake import pinned,export_xml
from scripts.check_len_switches_topology import review
from circuit2vult.kicad import parse_kicad_xml
from circuit2dsp.native_hierarchy_source import _parse_native,_literal
from circuit2dsp.native_pcb_pair import _children,_field
PDFS={"J109-D.pdf":"9344ba314a07916ab76cc763d210ccf089b7b53d0b159ef0e10a8fc24927b87d",
      "onsemi-2n3906.pdf":"907fbb89066450f3c208a32b359f7a05a47125350978727c5d3a2244aa5aedcf"}
PAGES={"J109-model-index.html":"1a74e682dc4d2b590abe192c0a45a5197e5c87b44965962fe0419627eb8ee40e",
       "2N3906T-model-index.html":"1f25d07f715ebb61eddd3129a39d8f88149d79fd17e4f0d27ce3936991ba554f"}
JFETS={"Q3","Q4","Q5","Q6","Q9","Q10","Q11","Q12"}
PNPS={"Q1","Q2","Q7","Q8"}
def measure(directory):
    files=pinned(directory);checked(directory,PDFS);pages=checked(directory,PAGES)
    j=subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"J109-D.pdf"),"-"],text=True,stderr=subprocess.PIPE)
    p=subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"onsemi-2n3906.pdf"),"-"],text=True,stderr=subprocess.PIPE)
    if "1. Drain, 2. Source, 3. Gate" not in j or "J109−D26Z" not in j or "2N3906TAR" not in p:
        raise ValueError("Exact reviewed datasheet fields differ.")
    if b"<span>J109</span>" not in pages["J109-model-index.html"] or b"<span>2N3906T</span>" not in pages["2N3906T-model-index.html"]:
        raise ValueError("Manufacturer index filter context differs.")
    xml,diag=export_xml(files)
    if diag:raise ValueError("Unexpected CAD diagnostic.")
    ledger={v["ref"]:v for v in review(xml)["ledger"]};root=parse_kicad_xml(xml)
    manufacturers={}
    for c in root.findall("components/comp"):
        ref=c.get("ref")
        if ref in JFETS|PNPS:
            f={v.get("name"):v.text for v in c.findall("fields/field")}
            part="J109-D26Z" if ref in JFETS else "2N3906TAR"
            if f.get("ManufacturerPartNum")!=part:raise ValueError("Original manufacturer part differs.")
            manufacturers[ref]={"part":part,"manufacturer":f.get("Manufacturer"),"literal_datasheet_url":f.get("Datasheet")}
    r=_parse_native(files["Switches.kicad_pcb"],"kicad_pcb")
    nets={int(v[1]):_literal(v[2]) for v in _children(r,"net")};rows=[]
    for footprint in _children(r,"footprint"):
        ref=_field(footprint,"Reference")
        if ref not in JFETS|PNPS:continue
        if _literal(footprint[1])!="-lmp-misc:TO-92_Inline_Wide":raise ValueError("Original transistor footprint differs.")
        pads=[]
        for pad in _children(footprint,"pad"):
            pin=_literal(pad[1]);net,=_children(pad,"net");at,=_children(pad,"at")
            if nets[int(net[1])]!=_literal(net[2]) or nets[int(net[1])]!=ledger[ref]["contacts"].get(pin):
                raise ValueError("Exact transistor board pad net differs.")
            pads.append({"pin":pin,"net":nets[int(net[1])],"shape":pad[3],"local_xy_mm":[float(at[1]),float(at[2])]})
        pads.sort(key=lambda v:v["pin"])
        if [(v["pin"],v["shape"],v["local_xy_mm"]) for v in pads]!=[("1","rect",[0.,0.]),("2","circle",[2.54,0.]),("3","circle",[5.08,0.])]:
            raise ValueError("Original numbered footprint geometry differs.")
        rows.append({"ref":ref,"pads":pads})
    if {v["ref"] for v in rows}!=JFETS|PNPS:raise ValueError("Exact device population differs.")
    return {"scope":"actual_exact_manufacturer_datasheet_and_local_numbered_pads_only","pdf_sha256":PDFS,"model_index_sha256":PAGES,
            "manufacturer_sources":{"JFET":"https://www.onsemi.com/download/data-sheet/pdf/j109-d.pdf","PNP":"https://www.onsemi.com/download/data-sheet/pdf/2n3906-d.pdf",
                                    "JFET_model_index":"https://www.onsemi.com/design/technical-documentation?rpn=J109&type=models",
                                    "PNP_model_index":"https://www.onsemi.com/design/technical-documentation?rpn=2N3906T&type=models"},
            "manufacturer_fields":manufacturers,"datasheet_pin_review":{"J109-D26Z":{"pin_functions":{"1":"D","2":"S","3":"G"},"page":1},
            "2N3906TAR":{"pin_functions":{"1":"E","2":"B","3":"C"},"page":2}},
            "board_pads":sorted(rows,key=lambda v:v["ref"]),"exact_model_downloads":{"J109-D26Z":"not_obtained","2N3906TAR":"not_obtained"},
            "absence_of_model_not_proven":True,"actual_semiconductor_models_qualified":False,
            "whole_circuit_DSP_qualified":False,"source_certified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),indent=2,allow_nan=False))
