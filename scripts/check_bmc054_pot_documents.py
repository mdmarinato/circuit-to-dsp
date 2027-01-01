"""Source-linked candidate Alpha pot drawings and bounded midpoint ratios."""
import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_intake import pinned
DUAL_LINK="https://www.taydaelectronics.com/potentiometer-variable-resistors/rotary-potentiometer/linear/100k-ohm-linear-dual-taper-potentiometer.html"
SINGLE_LINK="https://www.taydaelectronics.com/potentiometer-variable-resistors/rotary-potentiometer/logarithmic/100k-ohm-logarithmic-taper-potentiometer-with-solder-lugs.html"
DUAL_PDF="https://www.taydaelectronics.com/datasheets/files/A-1937.pdf"
SINGLE_PDF="https://www.taydaelectronics.com/datasheets/files/RV16AF-10-17K.pdf"
DUAL_SHA="11e6c1b2221c831a199058680ddee668cc7215406391d67983197e425c9021b7"
SINGLE_SHA="32fcb9a370171f41681c00e44bdee922bc1f122fafb9828b487ff883941070de"
def check_file(path,digest):
    path=Path(path)
    if path.is_symlink()or not path.is_file()or sha256(path.read_bytes()).hexdigest()!=digest:raise ValueError("Pinned candidate drawing differs")
def measure(directory,dual,single):
    import fitz
    d=pinned(directory)
    with fitz.open(stream=d["documentation.pdf"],filetype="pdf")as doc:
        links={q.get("uri")for q in doc[2].get_links()}
        if links!={DUAL_LINK,SINGLE_LINK}:raise ValueError("Author BOM links changed")
    check_file(dual,DUAL_SHA);check_file(single,SINGLE_SHA)
    text=" ".join(subprocess.check_output(["pdftotext","-layout",str(dual),"-"],text=True).split())
    for phrase in ("RV16A01F-20-17K","150° 10-25","150° 40-60","3dB MAX","2dB MAX","20MAX","20％"):
        if phrase not in text:raise ValueError("Candidate electrical text differs: "+phrase)
    # Single PDF was visually reviewed because the electrical table is raster.
    with fitz.open(single)as doc:
        if len(doc)!=7 or len(doc[1].get_image_info())<1 or len(doc[3].get_image_info())<1:raise ValueError("Candidate single visual pages differ")
    return {"scope":"BMC054_author_linked_candidate_alpha_pots_document_scope",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"author_BOM_links":sorted(links),
            "dual_candidate_pdf_url":DUAL_PDF,"dual_candidate_pdf_sha256":DUAL_SHA,"single_candidate_pdf_url":SINGLE_PDF,"single_candidate_pdf_sha256":SINGLE_SHA,
            "dual_candidate_family":"RV16A01F-20-17K-XXXX-3","single_candidate_family":"RV16AF-10-17K-xxx",
            "candidate_terminal_roles":{"1":"end","2":"wiper","3":"end"},
            "candidate_total_track_tolerance_fraction":.2,"candidate_nominal_100k_residual_max_ohm":20,
            "candidate_center_angle_deg":150,"candidate_A_V12_over_V13_interval":[.10,.25],"candidate_B_V12_over_V13_interval":[.4,.6],
            "conditional_LEV_wiper_over_ground_unloaded_midpoint_interval":[.75,.9],
            "dual_candidate_tracking_test":{"voltage_v":2,"frequency_hz":1000,"volume_range_db":[-40,0],"volume_max_delta_db":3,"tone_center_max_delta_db":2},
            "dual_placement_pattern_mm":[5.,5.],"dual_placement_has_numbered_physical_gang_contacts":False,
            "candidate_exact_installed_part_or_pcb_remap_qualified":False,"right_HVOL_contact_mapping_qualified":False,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--dual",type=Path,required=True);p.add_argument("--single",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.dual,a.single),sort_keys=True,separators=(",",":"),allow_nan=False))
