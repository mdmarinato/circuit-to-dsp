"""Pinned manufacturer capsule listing: test fixture is not a DC capsule model."""
import argparse
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc101_intake import pinned,MIC_LINK
MODEL="OBO-04FP-0A-1F0"
MANUFACTURER_URL="https://www.obopro2.com/products/microphone/microphone/"
MANUFACTURER_SHA="77fe308eff50a7661d65e7819d78ea2ee025fe7d9d228ed2b880192046918757"

class TableRows(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.rows=[];self.row=None;self.cell=None
    def handle_starttag(self,tag,attrs):
        if tag=="tr":self.row=[]
        elif tag in ("th","td") and self.row is not None:self.cell=[]
    def handle_data(self,data):
        if self.cell is not None:self.cell.append(data)
    def handle_endtag(self,tag):
        if tag in ("th","td") and self.cell is not None and self.row is not None:
            self.row.append(" ".join("".join(self.cell).split()));self.cell=None
        elif tag=="tr" and self.row is not None:self.rows.append(self.row);self.row=None

def manufacturer(path):
    path=Path(path)
    if path.is_symlink()or not path.is_file():raise ValueError("Manufacturer page missing")
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=MANUFACTURER_SHA:raise ValueError("Manufacturer listing changed")
    parser=TableRows();parser.feed(raw.decode("utf-8"))
    rows=[q for q in parser.rows if q and q[0]==MODEL]
    if len(rows)!=1 or rows[0][2:6]!=["1.5V","1.5K","-40±3","9.7 * 6.7"]:
        raise ValueError("Candidate row changed")
    headers=[q for q in parser.rows if q[:1]==["Model No."]]
    if not any(q[2:6]==["Testing Condition","Load Resistance","Sensitivity","Dimension"]for q in headers):
        raise ValueError("Candidate table headers changed")
    return rows[0][2:6]

def measure(directory,html):
    import fitz
    d=pinned(directory)
    with fitz.open(stream=d["documentation.pdf"],filetype="pdf")as doc:
        if MIC_LINK not in [q.get("uri")for q in doc[2].get_links()]:raise ValueError("Author link changed")
    row=manufacturer(html)
    rth=33000+33000*100000/(33000+100000)
    return {"scope":"BMC101_author_linked_seller_identification_candidate_manufacturer_listing_only",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),
            "author_capsule_link":MIC_LINK,
            "seller_current_url":"https://www.taydaelectronics.com/condenser-microphone-1-5k-ohm-1-5v.html",
            "seller_listing_sku_observed_not_byte_pinned":"A-5010","seller_listing_model_observed_not_byte_pinned":MODEL,
            "manufacturer_url":MANUFACTURER_URL,"manufacturer_sha256":MANUFACTURER_SHA,
            "manufacturer_model":MODEL,"manufacturer_table_cells":row,
            "manufacturer_test_supply_v":1.5,"manufacturer_test_load_resistance_ohm":1500,
            "manufacturer_sensitivity_db_center":-40,"manufacturer_sensitivity_db_range":3,
            "manufacturer_table_does_not_define_capsule_DC_resistance":True,
            "conditional_circuit_thevenin_r_ohm":rth,"conditional_circuit_thevenin_open_v":[12*100000/133000,15*100000/133000],
            "fixture_matches_circuit":False,"full_datasheet_bytes_pinned":False,
            "actual_fitted_capsule_confirmed":False,"actual_capsule_DC_current_and_acoustic_response_qualified":False,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--html",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.html),sort_keys=True,separators=(",",":"),allow_nan=False))
