"""Author-archived SCANNER part documents, exact documentary pin conflict."""
import argparse,csv,io,json,sys
from hashlib import sha1,sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_intake import pinned
from scripts.check_super_scanner_visual_ledger import ROOT_PINS,CHANNEL_PINS
PART_DOCS={
"P0915N.pdf":("P0915N-ECxx - 6mm Round Shaft Fast Pots.pdf","d047669a5842cdf8012f3049fa108fd9f014f389ec47ba9c9c6710620082fab3","d7df42ee0140cf84af53627650ccd3deda9a0471"),
"VAOL-3LAE2.pdf":("VAOL-3LAE2 - Red Led 3mm With Flange.pdf","4d808b4fac9af02368a2f2a68f087771be4810764649dd523dba0256a4334806","4ca0c93a774427170284ca4ed2804c71d9ec27c4"),
"WQP-WQP518MA.pdf":("WQP-WQP518MA - Thonkiconn Jack.pdf","e268002a622e9818141dc0177840efea94fb2e2a6ab6d57e5646d2efe549afe7","73223217969f32361a2d7f8c2510de1109beb4c9")}

def part_documents(directory):
    out={}
    for name,(upstream,expected,git)in PART_DOCS.items():
        p=Path(directory)/name
        if p.is_symlink()or not p.is_file():raise ValueError("Missing exact original part document: "+name)
        b=p.read_bytes()
        if sha256(b).hexdigest()!=expected or sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=git:raise ValueError("Pinned part document differs: "+name)
        out[name]={"author_archive_path":"Production Modules/_datasheets/"+upstream,"sha256":expected,"git_blob_sha1":git}
    return out

def review_bom(raw):
    rows=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    mpn={ref.strip():r["Comment"]for r in rows for ref in r["Designator"].split(",")}
    wants={**{r:"P0915N-EC15BR100K"for r in ("R1","R5")},
           **{r:"WQP-WQP518MA"for r in ("J1","J3",*(f"J4_{i}"for i in range(1,5)))},
           **{f"D4_{i}":"VAOL-3LAE2"for i in range(1,5)}}
    if any(mpn.get(k)!=v for k,v in wants.items()):raise ValueError("Exact source part orderable does not match archived documents")
    return wants

def measure(directory,documents):
    source=pinned(directory);docs=part_documents(documents);parts=review_bom(source["jlcpcb/scanner_REV2_JLCBOM.csv"])
    if ROOT_PINS["J1"]!=("NC_J1_1","cv1","GND")or ROOT_PINS["J3"]!=("NC_J3_1","cv3","GND")or CHANNEL_PINS["J4"]!=("jack_normal","jack_tip","GND"):
        raise ValueError("Previously visually reviewed source pin labels differ")
    # Drawing schematic on author-archived WQP sheet connects the switch
    # between 2 and 3; source schematic labels the candidate switch 1 and 2.
    # No same-number physical/PCB mapping is inferred from this mismatch.
    vendor_switch=(2,3);source_switch=(1,2)
    negative=source["jlcpcb/scanner_REV2_JLCBOM.csv"].replace(b"P0915N-EC15BR100K",b"P0915N-EC15AR100K",1)
    try:review_bom(negative)
    except ValueError:refused=True
    else:raise ValueError("Different taper control escaped")
    return {"scope":"author_archived_exact_part_documents_and_visible_pin_label_conflict_no_installed_claim",
            "part_documents":docs,"source_part_orderable_by_ref":parts,
            "pot_manufacturer_document":{"maker":"TT Electronics / BI Technologies","issue":"B 04/2019","part":"P0915N-EC15BR100K",
            "taper":"B linear","nominal_ohms":100000,"standard_resistance_tolerance_fraction":.2,"residual_resistance_max_ohm":20,
            "mechanical_travel_degrees":300,"mechanical_travel_tolerance_degrees":10,"taper_chart_page":7,"exact_orderable_listed_page":8},
            "jack_document":{"part":"WQP-WQP518MA","vendor_drawing_switch_contact_pair":vendor_switch,
            "source_PDF_switch_contact_pair":source_switch,"source_PDF_ground_pin":3,"same_number_mapping_conflicts":vendor_switch!=source_switch,
            "actual_library_footprint_remap_unknown":True,"physical_contact_state_qualified":False},
            "LED_document":{"maker":"VCC","part":"VAOL-3LAE2","forward_voltage_typical_V":1.8,"forward_voltage_max_V":2.,
            "forward_test_current_A":.02,"reverse_voltage_absolute_max_V":5.,"average_forward_current_absolute_max_A":.03,
            "actual_circuit_current_voltage_or_brightness_qualified":False},
            "different_pot_taper_control_refused":refused,"third_party_datasheets_redistributed":False,
            "actual_installed_part_and_native_footprint_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--documents",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.documents),sort_keys=True,separators=(",",":"),allow_nan=False))
