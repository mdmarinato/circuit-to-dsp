"""Exact author-archived controls and jack documents, not installed-part certification."""
import argparse,json,re,sys
from hashlib import sha1,sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_intake import pinned
from scripts.check_super_vcas_visual_boundary import BOM,bom_rows
from scripts.check_super_svfs_v2164 import page
from scripts.check_super_scanner_parts import PART_DOCS

ARCHIVE={
    "AUTHOR_PTA2043.pdf":("PTA2043-2015DPB103 - 10k Slide Pot.pdf","ac3a38d311196f8978045b54943a6a7d665eea5581d6bd56784a735c96104500","f04878608fcb677c3980bf22c461d644c10da24f"),
    "AUTHOR_RV9012.pdf":("RV9012NO-PA25B7.0-value-000-W3.0.pdf","f39ec4b6c9e0b3b6e1a56918c46f36d7d220ac65dc09d7e1af8fa9c44135cb69","17289cdcf658b154458b90dbfd6f57ea14b8bc6f"),
    "WQP-WQP518MA.pdf":PART_DOCS["WQP-WQP518MA.pdf"],
}
CURRENT_SHA="834c576027bb26f3f0983f35cf2ac48e6357bfe508f1a471ccb9f82488760d55"
CURRENT_URL="https://www.bourns.com/docs/product-datasheets/pta.pdf"

def exact(path,digest,git=None):
    if path.is_symlink() or not path.is_file():raise ValueError("Missing exact part document")
    b=path.read_bytes()
    if sha256(b).hexdigest()!=digest or (git and sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=git):
        raise ValueError("Exact part document differs")
    return path

def compare(raw):
    rows=bom_rows(raw)
    expected={}
    for i in (1,2):
        expected.update({f"{r}_{i}":"PTA2043-2015DPB103" for r in ("U4","U7")})
        expected.update({f"{r}_{i}":"RV9012NO-PA25B7.0 Tall Trimmer 10k" for r in ("R29","R45")})
        expected.update({f"J{r}_{i}":"WQP-WQP518MA" for r in range(1,7)})
    if any(rows.get(k)!=v for k,v in expected.items()):raise ValueError("Original VCAs control/jack BOM differs")
    return expected

def measure(directory,part_dir):
    source=pinned(directory);original=compare(source[BOM]);documents={}
    for name,(upstream,digest,git) in ARCHIVE.items():
        path=(part_dir if name.startswith("WQP-") else directory)/name
        exact(path,digest,git)
        documents[name]={"author_archive_path":"Production Modules/_datasheets/"+upstream,"sha256":digest,"git_blob_sha1":git}
    archived=directory/"AUTHOR_PTA2043.pdf"
    recent=exact(directory/"BOURNS_PTA_DATASHEET.pdf",CURRENT_SHA)
    oldtext=page(archived,1,4);newtext=page(recent,1,4)
    common_patterns=(r"20\s*=\s*20 mm",r"3\s*=\s*Single Gang",r"0\s*=\s*No Detent",r"15\s*=\s*15 mm",
                     r"B\s*=\s*Linear Taper",r"10,000\s+103",r"500 ohms or 1 % max\.")
    if not all(re.search(p,t)for t in (oldtext,newtext)for p in common_patterns) or "REV. 04/21" not in oldtext or "REV. 08/25" not in newtext:
        raise ValueError("PTA order code or revision changed")
    if not re.search(r"Standard Resistance Tolerance.*±20 %",oldtext) or not re.search(r"1 KΩ<R<1 MΩ.*±20%",newtext):
        raise ValueError("PTA tolerance statement changed")
    rv=page(directory/"AUTHOR_RV9012.pdf",1,1)
    if "280° Rotation" not in rv or "Hong Yuan Electronic Technology" not in rv:
        raise ValueError("Original rotary drawing differs")
    negative=[]
    for name,modified in (
        ("slider_wrong_taper",source[BOM].replace(b"PTA2043-2015DPB103",b"PTA2043-2015DPA103")),
        ("rotary_wrong_nominal_value",source[BOM].replace(b"Tall Trimmer 10k",b"Tall Trimmer 100k")),
        ("different_jack",source[BOM].replace(b"WQP-WQP518MA",b"UNKNOWN-JACK"))):
        try:compare(modified)
        except ValueError:negative.append(name)
        else:raise ValueError("Different part escaped")
    return {"scope":"original_VCAs_exact_author_control_and_jack_documents_not_native_mapping",
            "source_BOM_orderables":original,"author_archived_documents":documents,
            "Bourns_current_document":{"url":CURRENT_URL,"sha256":CURRENT_SHA,"revision":"08/25"},
            "Bourns_PTA2043_archived_revision":"04/21",
            "slider":{"nominal_ohm":10000,"standard_tolerance_fraction":.2,"taper":"B linear",
                      "travel_mm":20,"lever_mm":15,"single_gang":True,"no_detent":True,
                      "residual_document_literal":"500 ohms or 1 % max.","wiper_pin":2,"end_pins":[1,3],
                      "actual_end_resistance_and_orientation":None},
            "rotary":{"nominal_BOM_ohm":10000,"archived_drawing_rotation_deg":280,
                      "wiper_pin":2,"end_pins":[1,3],"archived_electrical_taper_and_tolerance":None},
            "jack":{"author_archived_document_switch_pair":[2,3],"source_PDF_symbol_switch_pair":[1,2],
                    "source_PDF_ground_pin":3,"same_number_mapping_conflicts":True,
                    "native_footprint_remap":None,"physical_contact_state_qualified":False},
            "negative_controls":negative,"third_party_documents_redistributed":False,
            "installed_part_and_native_footprint_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--part-docs",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.part_docs),sort_keys=True,separators=(",",":"),allow_nan=False))
