"""Original dated CV spreader source with four outputs and taper discrepancy."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from http.server import HTTPServer
from pathlib import Path
from threading import Thread

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_intake import Quiet,call

HASHES={"index.html":"e85cc710a9e12e657b44dadfeb5c868276a6824d648bd16c44f10b5523032570",
        "documentation.pdf":"d486d9e1220960041758b7c1ceffad332aca581de23b5d27b99ffbf2bb919e96"}


def pinned(directory):
    result={}
    for n,d in HASHES.items():
        p=Path(directory)/n
        if p.is_symlink()or not p.is_file():raise ValueError("Missing exact author asset")
        raw=p.read_bytes()
        if sha256(raw).hexdigest()!=d:raise ValueError("Original author source differs")
        result[n]=raw
    return result


def measure(directory):
    original=pinned(directory)
    flat=" ".join(subprocess.check_output(["pdftotext","-layout",str(directory/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("BMC041. CV Spreader","Last updated 3-7-2016","TL074 2","TL072 1","100k ohm 26",
                   "1K ohm 4","A100K ohm Pot 2","PCB is marked for linear taper",".01uf 6","10uf 2","Jack 6"):
        if phrase not in flat:raise ValueError("Source text differs: "+phrase)
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:result={route:call(server.server_address,route,original["documentation.pdf"],"application/pdf")
                    for route in ("/circuit-graph","/schematic-review?page=3","/convert")}
        finally:server.shutdown();t.join()
    if result["/circuit-graph"]["http"]!=422 or result["/convert"]["http"]!=422:
        raise ValueError("Incomplete image source accepted")
    return {"scope":"BMC041_original_four_output_CV_spreader_visible_source",
            "source_sha256":HASHES,"document_literal_date":"3-7-2016","schematic_page":3,
            "bom_pages":[3,4],"author_pdf":result,"visible_rails_v":[-12,12],
            "author_page_claims_12_and_15_compatibility":True,
            "visible_ic_packages":{"TL074P":2,"TL072P":1},"visible_signal_sections":10,
            "visible_spread_pots":{"SPREAD":"A100K","CVATTN":"A100K"},
            "taper_discrepancy":{"PCB_marked":"linear","BOM_and_schematic":"log","actual_fitted":None},
            "visible_main_input_shunt_ohm":100000,"visible_sum_and_feedback_ohm":100000,
            "visible_outputs":["+1","+2","-1","-2"],"visible_output_series_ohm":1000,
            "visible_ideal_spread_multiples":[1,2,-1,-2],
            "visible_supply_filter_ohm":10,"visible_power_bulk_f_each":10e-6,"visible_power_bypass_f_each":.01e-6,
            "native_package_membership_and_jack_contacts_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
