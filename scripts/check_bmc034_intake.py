"""Original BMC034 two distinct revisions and the linked updated version-one warning."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from http.server import HTTPServer
from threading import Thread
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_intake import Quiet,call
HASHES={"index.html":"daad32944dfc6d284f3a1d2edd771cbb8bb3060ab8f50bf9d2d89875d6031525",
        "documentation.pdf":"e79fa70b48115e68a752968a9a8988ff200ae7dffce3d8ef1f30cd6399abf3b0",
        "documentation1.pdf":"d12fc27f43536193fa203a6293c7277313b44f081f90bb899f72bdd06e5cf56c",
        "documentation2.pdf":"64e12fcf5d5c329497fb05711da13295f3146d96b6f0d6fc6d400fed3733fd82"}
def pinned(directory):
    out={}
    for n,d in HASHES.items():
        p=Path(directory)/n
        if p.is_symlink()or not p.is_file():raise ValueError("Original source missing")
        b=p.read_bytes()
        if sha256(b).hexdigest()!=d:raise ValueError("Pinned source differs")
        out[n]=b
    return out
def measure(directory):
    import fitz
    d=pinned(directory)
    texts=[" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/n),"-"],text=True).split())for n in ("documentation.pdf","documentation2.pdf")]
    for phrase in ("Last updated 6/12/15","4.7K 1","0.02uf 4"):
        if phrase not in texts[0]:raise ValueError("Version 1 text differs: "+phrase)
    for phrase in ("Last updated August 17, 2022","47K 1","180K 1","0.022uf 4","Version 1.1 changes","non inverting input"):
        if phrase not in texts[1]:raise ValueError("Version 1.1 text differs: "+phrase)
    with fitz.open(stream=d["documentation2.pdf"],filetype="pdf")as doc:
        if len(doc)!=7 or not any("documentation1.pdf" in str(q.get("uri",""))for q in doc[0].get_links()):raise ValueError("Original version link differs")
    linked=" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"documentation1.pdf"),"-"],text=True).split())
    if "missing a connection from the negative power rail's filter to ground" not in linked or "missing a connection from the negative power rail's filter to ground" in texts[0]:
        raise ValueError("Version-one warning differs")
    results={}
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            for n in ("documentation.pdf","documentation1.pdf","documentation2.pdf"):
                results[n]={route:call(server.server_address,route,d[n],"application/pdf")for route in ("/circuit-graph","/schematic-review?page=3","/convert")}
        finally:server.shutdown();t.join()
    if any(v["/circuit-graph"]["http"]!=422 or v["/convert"]["http"]!=422 for v in results.values()):raise ValueError("Unqualified PDF accepted")
    return {"scope":"BMC034_distinct_original_versions_with_linked_ground_warning_and_filter_values",
            "source_sha256":HASHES,"author_pdf":results,"dates":["2015-06-12","2022-08-17"],
            "version1_clock_normal_series_ohm":0,"version1_1_clock_normal_series_ohm":47000,
            "version1_freq_sum_ohm":100000,"version1_1_freq_sum_ohm":180000,"version1_freq_negative_end_series_ohm":4700,
            "version1_1_freq_negative_end_series_ohm":0,
            "comparator_drawings":{"version1":{"12":"CT","13":"threshold"},"version1_1":{"12":"CT","13":"threshold"}},
            "version1_1_prose_comparator_CT":"noninverting","version1_1_crossing_no_junction_visible":True,
            "linked_version1_ground_jumper_warning":True,"actual_first_board_ground_jumper_population":None,
            "version1_filter_cap_drawing_f":22e-9,"version1_filter_cap_BOM_f":20e-9,"version1_1_filter_cap_drawing_and_BOM_f":22e-9,
            "version1_FMOD_drawing":"B100K","version1_1_FMOD_drawing":"A100K","version1_1_BOM_population":{"B100K":3,"A100K":1},
            "visible_filter_section_count":1,"author_module_filter_count":2,"unshown_second_filter_exact_pin_mapping_qualified":False,
            "actual_switch_timing_board_and_package_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
