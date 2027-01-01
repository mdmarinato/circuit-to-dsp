"""Pinned original Super Synthesis VCAs revision 2, native/PDF intake boundaries."""
import argparse,json,sys
from hashlib import sha1,sha256
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_intake import Quiet,call,REVISION
HASHES={
  "ROOT-README.md": "dbf939f3ab56530f294809c5b8628ff82728e0cd8f7bb26f9e06b449c5464927",
  "PRODUCTION-README.md": "b73b49967df23d9fa4b02aa2ef76d7831ee2740d893edc7149ab190437d20f7a",
  "VCAs_REV2_SCHEMATIC.pdf": "c1f85d99b585e7b2a135f281b0db8840bd6d8217e403145b054a5547aa26b16f",
  "diptrace/VCAs_REV2.dch": "09c4127f9e54b870ca41f249f5c4fc71751b9f3f5857b3a000b4b4b48c75d119",
  "diptrace/VCAs_REV2.dip": "403ce72ef76dd6f9e83c57751c6e5ec4667de3835f6ccdc9d1a7eba9ce5131d1",
  "diptrace/VCAs_REV2_PANEL.dip": "c7a54609f180cbc3244dcc56cb71cede6cbd46c7965ca8d642cd34c633ee09dc",
  "jlcpcb/VCAS_2022_REV1_JLCXY.csv": "54b1f221a171024d228dc75ae7401368881262598f1b1450afaae28736560fd7",
  "jlcpcb/VCAS_2022_REV2_JLCBOM.csv": "c6c28a3a308685afefca9b0d5600419ae8eca68b2b89057637db23171100375a",
  "jlcpcb/VCAs_2022_REV2_gerber.zip": "3d46d496dedb6d16c701430901b7d1d3717c2a3bc6c0e83620ebbc26d2b05820"
}
GIT_HASHES={
  "ROOT-README.md": "b05ae761e296bba052034462941c490e2274c830",
  "PRODUCTION-README.md": "0cfe99c94ca79fe70f6aa490b67c786773b4c377",
  "VCAs_REV2_SCHEMATIC.pdf": "bf651263721cb23d63f35f7df3f4cc87251c5f77",
  "diptrace/VCAs_REV2.dch": "806f5e3083e5218332515d9195c0523c811de8ef",
  "diptrace/VCAs_REV2.dip": "9181d770799312ddb6ec0d617bb1d619deb27225",
  "diptrace/VCAs_REV2_PANEL.dip": "d11b73830df36753b6fad5b94e14d23095d78481",
  "jlcpcb/VCAS_2022_REV1_JLCXY.csv": "6d1d821290b788a2a22e91796de3817ac1b7397b",
  "jlcpcb/VCAS_2022_REV2_JLCBOM.csv": "ae2f85a5a8dc16d00c1ee7fd236031927d948948",
  "jlcpcb/VCAs_2022_REV2_gerber.zip": "40f6222eb4e601070b560acd0a8b9595ee872eac"
}

def pinned(directory):
    out={}
    for name,expected in HASHES.items():
        p=Path(directory)/name
        if p.is_symlink()or not p.is_file():raise ValueError("Missing pinned original: "+name)
        data=p.read_bytes()
        if sha256(data).hexdigest()!=expected or sha1(f"blob {len(data)}\0".encode()+data).hexdigest()!=GIT_HASHES[name]:raise ValueError("Pinned source differs: "+name)
        out[name]=data
    if not all(b"[CC0]"in out[n]for n in ("ROOT-README.md","PRODUCTION-README.md")) or b"4 high performance VCAs with flexible mixer capabilities"not in out["PRODUCTION-README.md"]:
        raise ValueError("Author license/scope differs")
    return out

def measure(directory):
    files=pinned(directory);source=files["diptrace/VCAs_REV2.dch"];pdf=files["VCAs_REV2_SCHEMATIC.pdf"]
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            native={route:call(server.server_address,route,source,"application/octet-stream")for route in ("/circuit-graph","/convert")}
            routes=("/circuit-graph",*(f"/schematic-review?page={i}"for i in range(1,3)),"/convert")
            author_pdf={route:call(server.server_address,route,pdf,"application/pdf")for route in routes}
        finally:server.shutdown();t.join()
    if any(x["http"]==200 for x in native.values()) or author_pdf["/convert"]["http"]==200:raise ValueError("Unqualified source unexpectedly converted")
    return {"scope":"pinned_original_VCAs_revision_2_native_refusal_and_PDF_intake","source_revision":REVISION,
            "source_sha256":HASHES,"source_git_blob_sha1":GIT_HASHES,"author_license":"CC0","native":native,"author_pdf":author_pdf,
            "author_scope":"four VCAs with mixer capabilities","author_pdf_visual_review_pages":2,
            "placement_filename_revision_1_vs_BOM_revision_2":True,"native_diptrace_pin_net_export_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
