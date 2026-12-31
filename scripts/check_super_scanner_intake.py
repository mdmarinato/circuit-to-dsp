"""Pinned original Super Synthesis SCANNER revision 2, no DipTrace conversion claim."""
import argparse,json,sys
from hashlib import sha1,sha256
from http.client import HTTPConnection
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from app import ConverterHandler
REVISION="95bfdeef4712208439dd99124231f5c0bdf0751f"
HASHES={
"ROOT-README.md":"dbf939f3ab56530f294809c5b8628ff82728e0cd8f7bb26f9e06b449c5464927",
"PRODUCTION-README.md":"b73b49967df23d9fa4b02aa2ef76d7831ee2740d893edc7149ab190437d20f7a",
"SCANNER_REV2_SCHEMATIC.pdf":"d855c897e776f7e40f426f7e235337da8842ff862929d08db3b24612b353c609",
"diptrace/scanner_rev2.dch":"868cc45571adf4a29ab131ad771dd348d9ffd40b5a1279c461348791fd0c7706",
"diptrace/scanner_rev2.dip":"d42050728c8cf8eb24f267166574807e194e86a454d267638330b9ba774f8edd",
"diptrace/scanner_rev2_panel.dip":"75e3eb31d50354d50f191b69e2fe369c160877a9a1c0914dbee49fe44cd68da6",
"jlcpcb/scanner_REV2_JLCBOM.csv":"b0db624e2f7320955c0a165b74106b3ee4eaefe0a5d6994bd1036aaf290b4f59",
"jlcpcb/scanner_REV2_JLCXY.csv":"0fa6c9cc4c6b97f3785f66a3d01f4bf39aca88d2e96141aef70a816622e4e107",
"jlcpcb/scanner_REV2_gerber.zip":"1ea768b4706655c53d9fc4fd05f6b17c986da0351d68b8eb5c5982b941bbf8e9"}
GIT_HASHES={
"ROOT-README.md":"b05ae761e296bba052034462941c490e2274c830","PRODUCTION-README.md":"0cfe99c94ca79fe70f6aa490b67c786773b4c377",
"SCANNER_REV2_SCHEMATIC.pdf":"caa6f89842d9f373466e51e60b284e82b0883e31","diptrace/scanner_rev2.dch":"336b8fca7bf2045982401e8f606d2e72010e0e0c",
"diptrace/scanner_rev2.dip":"9684bd62ba7ad291a98913d78dd2484bf896c8de","diptrace/scanner_rev2_panel.dip":"7114d15a5b01d8facf020290788e56d1c54327cb",
"jlcpcb/scanner_REV2_JLCBOM.csv":"ee1d375c7d00e53a40291c4773242ecd1e923f25","jlcpcb/scanner_REV2_JLCXY.csv":"b780f3e27c92795c87bff220f921fea7532cc288",
"jlcpcb/scanner_REV2_gerber.zip":"20e4a7f83f7402f9c9ca67670d9739f856b938b3"}

def pinned(directory):
    out={}
    for name,expected in HASHES.items():
        p=Path(directory)/name
        if p.is_symlink()or not p.is_file():raise ValueError("Missing pinned original: "+name)
        data=p.read_bytes()
        if sha256(data).hexdigest()!=expected or sha1(f"blob {len(data)}\0".encode()+data).hexdigest()!=GIT_HASHES[name]:raise ValueError("Pinned source differs: "+name)
        out[name]=data
    if not all(b"[CC0]" in out[n] for n in ("ROOT-README.md","PRODUCTION-README.md")) or b"CV part of a 4-way crossfader" not in out["PRODUCTION-README.md"]:
        raise ValueError("Original author scope/license differs")
    return out

class Quiet(ConverterHandler):
    def log_message(self,*args):pass

def call(addr,route,data,ctype):
    conn=HTTPConnection(*addr,timeout=90)
    try:
        conn.request("POST",route,data,{"Content-Type":ctype,"X-PDF-Intake":"1"})
        r=conn.getresponse();raw=r.read();v={"http":r.status}
        if r.getheader("Content-Type","").startswith("application/json"):
            b=json.loads(raw)
            for k in ("kind","status","message","native_topology"):
                if k in b:v[k]=b[k]
            if isinstance(b.get("pages"),list):v["pages"]=[{k:p[k] for k in ("kind","vector_objects","image_objects")if k in p}for p in b["pages"]]
            if isinstance(b.get("symbols"),list):v["symbol_count"]=len(b["symbols"])
            if "source" in b or "c_source" in b:raise ValueError("Unexpected source generated from unqualified input")
        else:v["body"]=raw.decode("utf-8",errors="replace")[:240].strip()
        return v
    finally:conn.close()

def measure(directory):
    files=pinned(directory);source=files["diptrace/scanner_rev2.dch"];pdf=files["SCANNER_REV2_SCHEMATIC.pdf"]
    with HTTPServer(("127.0.0.1",0),Quiet) as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            native={route:call(server.server_address,route,source,"application/octet-stream") for route in ("/circuit-graph","/convert")}
            author_pdf={route:call(server.server_address,route,pdf,"application/pdf") for route in ("/circuit-graph","/schematic-review?page=1","/schematic-review?page=2","/convert")}
        finally:server.shutdown();t.join()
    if any(x["http"]==200 for x in native.values()) or author_pdf["/convert"]["http"]==200:raise ValueError("Unqualified input unexpectedly activated conversion")
    return {"scope":"pinned_original_SCANNER_revision_2_native_refusal_and_PDF_intake","source_revision":REVISION,"source_sha256":HASHES,
            "source_git_blob_sha1":GIT_HASHES,"author_license":"CC0","native":native,"author_pdf":author_pdf,
            "author_scope":"four-channel crossfader CV control, not audio VCA","author_pdf_visual_review_pages":2,
            "native_diptrace_pin_net_export_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
