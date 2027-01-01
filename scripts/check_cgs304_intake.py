"""Original manufacturer data, link/metadata-only; no drawing redistribution."""
import argparse,io,json,subprocess,sys
from hashlib import sha256
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_intake import Quiet,call
HASHES={"cgs304-schematics.pdf":"4f80be708cacd6ad79bf832a16f3458ab657fb58e28df767d381ca5d20c9e1c4",
        "kc-2-cgs304.pdf":"f6ba76f08b00e0914f743fe3694a7c5d659414a0435fccfaa349d6a23b9699cb",
        "cgs304-pcb.jpg":"d6d9498b5a97cb58d00756e5837f5b8443eefca1294a829ab7176bcdd72c508b"}

def pinned(directory):
    out={}
    for k,want in HASHES.items():
        p=Path(directory)/k
        if p.is_symlink()or not p.is_file():raise ValueError("Missing manufacturer source")
        b=p.read_bytes()
        if sha256(b).hexdigest()!=want:raise ValueError("Manufacturer exact asset changed")
        out[k]=b
    return out

def pdftext(path):
    return subprocess.check_output(["pdftotext","-layout",str(path),"-"],text=True,timeout=30)

def measure(directory):
    f=pinned(directory)
    drawing=pdftext(directory/"cgs304-schematics.pdf")
    bom=pdftext(directory/"kc-2-cgs304.pdf")
    if not all(s in drawing for s in ("CGS304 - DC Mixer","27/07/2021","3.0","47pF","10uF 50V","Duplication or manufacturing rights")):
        raise ValueError("Reviewed manufacturer issue differs")
    if not all(s in bom for s in ("Component Kit V3.0","47pF","NB: Optional","10uF 35V","TL072","330R","100K")):
        raise ValueError("Reviewed manufacturer BOM differs")
    with Image.open(io.BytesIO(f["cgs304-pcb.jpg"]))as image:
        image.verify()
    with Image.open(io.BytesIO(f["cgs304-pcb.jpg"]))as image:
        size=list(image.size);fmt=image.format
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            pdf=f["cgs304-schematics.pdf"]
            results={route:call(server.server_address,route,pdf,"application/pdf")
                for route in ("/circuit-graph","/schematic-review?page=1","/schematic-review?page=2","/convert")}
        finally:server.shutdown();t.join()
    if results["/convert"]["http"]==200:raise ValueError("Unexpected conversion of manufacturer drawing")
    return {"scope":"CGS304_revision_3_exact_manufacturer_source_metadata_and_review_boundary",
            "source_sha256":HASHES,"manufacturer_drawing_issue":"2021-07-27 rev 3.0",
            "source_rights":"manufacturer reserves duplication and manufacturing rights",
            "drawing_redistributed":False,"author_pdf":results,
            "PCB_image":{"format":fmt,"dimensions_px":size,"observed_kind":"PCB artwork rendering, not populated photo"},
            "manual_partial_topology":{"signal_input_count":6,"first_stage":"inverting","second_stage":"inverting",
                 "second_stage_feedback_pickoff":"after 330 ohm output series resistor","overall_nominal_polarity":"noninverting",
                 "optional_feedback_capacitor":True,"actual_optional_population":None},
            "supply_capacitor_rating_PDF_V":50,"supply_capacitor_rating_BOM_V":35,
            "installed_capacitor_voltage_rating_V":None,"native_pin_net_export_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
