"""Pinned original Super Synthesis SVFs revision 3, native/PDF intake boundaries."""
import argparse,json,sys
from hashlib import sha1,sha256
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_intake import Quiet,call,REVISION
HASHES={
"ROOT-README.md":"dbf939f3ab56530f294809c5b8628ff82728e0cd8f7bb26f9e06b449c5464927",
"PRODUCTION-README.md":"b73b49967df23d9fa4b02aa2ef76d7831ee2740d893edc7149ab190437d20f7a",
"SVFs_REV3_SCHEMATIC.pdf":"ea8944609d0828594954b70f317d890336c9f613188e7e0410b78d91f57b6f5a",
"diptrace/SVFs_REV3.dch":"0f8c1f2462d1ddf6282db80647c93dc941749ec0dc940fac36b4315e1397b0b0",
"diptrace/SVFs_REV3.dip":"93258cdd5264bc5bc8855456316c83ece973b2de3b3ab8b0b5891da0f364eac7",
"diptrace/SVFs_REV3_PANEL.dip":"c2b67db16ba5a920076932b52e3cee39cd8a82de7fde779e0c37a153fd232ede",
"jlcpcb/SVFs_2164_2021_REV3_JLCBOM.csv":"d2b766be03c746abae2a9c85a1b29f36525565d7a6282265409d54861dcedb98",
"jlcpcb/SVFs_2164_2021_REV3_JLCXY.csv":"0dc7454ba1c47244880068aeca3c32d38becf4edaee2c75e4ca736d0b3ddfc19",
"jlcpcb/SVFs_2164_2021_REV3_gerber.zip":"8466202b139282548600576904084283309c2ea0b66272af5c6ce577017041e3"}
GIT_HASHES={
"ROOT-README.md":"b05ae761e296bba052034462941c490e2274c830","PRODUCTION-README.md":"0cfe99c94ca79fe70f6aa490b67c786773b4c377",
"SVFs_REV3_SCHEMATIC.pdf":"787ad7cb0a9e2c82e13b3eece7bb6e385c825f85","diptrace/SVFs_REV3.dch":"3c93fc1865ec30a47afe80dba79a0bf98a7cad2d",
"diptrace/SVFs_REV3.dip":"e658aab58ffabef578dba92ed3aef710abf5b308","diptrace/SVFs_REV3_PANEL.dip":"e294f84cd737a9ff08be23e5285eb69a92c24686",
"jlcpcb/SVFs_2164_2021_REV3_JLCBOM.csv":"eaa20f1002eee09721cb31a82d055706d6a53b53","jlcpcb/SVFs_2164_2021_REV3_JLCXY.csv":"4684c95b4994f6b5717420930c9ea07ea8d35ed8",
"jlcpcb/SVFs_2164_2021_REV3_gerber.zip":"3c5420a66b8e698514b36b4ce03f7dc0083e91ce"}

def pinned(directory):
    out={}
    for name,expected in HASHES.items():
        p=Path(directory)/name
        if p.is_symlink()or not p.is_file():raise ValueError("Missing pinned original: "+name)
        data=p.read_bytes()
        if sha256(data).hexdigest()!=expected or sha1(f"blob {len(data)}\0".encode()+data).hexdigest()!=GIT_HASHES[name]:raise ValueError("Pinned source differs: "+name)
        out[name]=data
    if not all(b"[CC0]"in out[n]for n in ("ROOT-README.md","PRODUCTION-README.md")) or b"dc-coupled state variable filters"not in out["PRODUCTION-README.md"]:
        raise ValueError("Author license/scope differs")
    return out

def measure(directory):
    files=pinned(directory);source=files["diptrace/SVFs_REV3.dch"];pdf=files["SVFs_REV3_SCHEMATIC.pdf"]
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            native={route:call(server.server_address,route,source,"application/octet-stream")for route in ("/circuit-graph","/convert")}
            routes=("/circuit-graph",*(f"/schematic-review?page={i}"for i in range(1,5)),"/convert")
            author_pdf={route:call(server.server_address,route,pdf,"application/pdf")for route in routes}
        finally:server.shutdown();t.join()
    if any(x["http"]==200 for x in native.values()) or author_pdf["/convert"]["http"]==200:raise ValueError("Unqualified source unexpectedly converted")
    return {"scope":"pinned_original_SVFs_revision_3_native_refusal_and_PDF_intake","source_revision":REVISION,
            "source_sha256":HASHES,"source_git_blob_sha1":GIT_HASHES,"author_license":"CC0","native":native,"author_pdf":author_pdf,
            "author_scope":"dual DC-coupled state variable filters","author_pdf_visual_review_pages":4,
            "native_diptrace_pin_net_export_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
