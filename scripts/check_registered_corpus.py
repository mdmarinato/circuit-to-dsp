"""Private corpus qualification. Generates only hashes/results, not source files."""
import argparse
import hashlib
from http.client import HTTPConnection
from http.server import HTTPServer
from io import BytesIO
from pathlib import Path
import json
import subprocess
import sys
from threading import Thread

import fitz
from PIL import Image, ImageOps
import PIL

opts = argparse.ArgumentParser(description=__doc__)
opts.add_argument("--assets", type=Path, required=True, help="private source directory")
opts.add_argument("--out", type=Path, required=True, help="new JSON report path")
args = opts.parse_args()
assets = args.assets.resolve()
out_path = args.out.resolve()
if out_path.exists():
    opts.error("choose a new report path")
repo = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(repo))
from app import ConverterHandler

def sha(data):
    return hashlib.sha256(data).hexdigest()

def page_pdf(path, page):
    with fitz.open(path) as d, fitz.open() as out:
        out.insert_pdf(d,from_page=page-1,to_page=page-1)
        return out.tobytes(garbage=4,deflate=True)

def embedded(path, xref):
    with fitz.open(path) as d:
        return d.extract_image(xref)["image"]

def normalized(data, pdf=False):
    if pdf:
        with fitz.open(stream=data,filetype="pdf") as d:
            p=d[0].get_pixmap(matrix=fitz.Matrix(2,2),alpha=False)
            im=Image.frombytes("RGB",(p.width,p.height),p.samples)
    else:
        im=ImageOps.exif_transpose(Image.open(BytesIO(data))).convert("RGB")
    im.thumbnail((1050,1050),Image.Resampling.LANCZOS)
    canvas=Image.new("RGB",(1100,1100),"white")
    canvas.paste(im,((1100-im.width)//2,(1100-im.height)//2))
    out=BytesIO()
    if pdf:
        canvas.save(out,format="PDF",resolution=144.0,title="Corpus probe",
                    creationDate="D:20261223220000Z",modDate="D:20261223220000Z")
    else:
        canvas.save(out,format="PNG")
    return out.getvalue()

class Quiet(ConverterHandler):
    def log_message(self,*a):
        pass

def call(addr, route, data, ctype, intake=False):
    conn=HTTPConnection(*addr,timeout=90)
    try:
        headers={"Content-Type":ctype}
        if intake:
            headers["X-PDF-Intake"]="1"
        conn.request("POST",route,data,headers)
        r=conn.getresponse()
        raw=r.read()
        out={"http":r.status}
        if r.getheader("Content-Type","").startswith("application/json"):
            b=json.loads(raw)
            if "pages" in b and isinstance(b["pages"],list):
                out["pages"]=[{k:p[k] for k in ("kind","vector_objects","image_objects") if k in p}
                              for p in b["pages"]]
            for k in ("kind","status","message","native_topology"):
                if k in b:out[k]=b[k]
            if "symbols" in b:out["symbol_count"]=len(b["symbols"])
            if "source" in b and isinstance(b["source"],str):
                out["source_sha256"]=sha(b["source"].encode())
            if "c_source" in b and isinstance(b["c_source"],str):
                out["c_sha256"]=sha(b["c_source"].encode())
            if "graph" in b and isinstance(b["graph"],dict):
                out["graph_parts"]=len(b["graph"].get("components",[]))
        elif r.status==200:
            out["sha256"],out["bytes"]=sha(raw),len(raw)
        else:
            out["message"]=raw.decode("utf8",errors="replace")[:240].strip()
        return out
    finally:
        conn.close()

def probe(addr,data,ctype,review=True):
    out={"sha256":sha(data),"bytes":len(data)}
    out["intake"]=call(addr,"/circuit-graph",data,ctype,True)
    if review:
        out["review"]=call(addr,"/schematic-review?page=1",data,ctype)
    out["convert"]=call(addr,"/convert",data,ctype)
    return out

pairs=(
    ("BMC055","skvcf.pdf",2,"skvcf.pdf",35,"Sallen-Key VCF",
     "https://www.bartonmusicalcircuits.com/skvcf/documentation.pdf",
     "Embedded populated board, manual page 6, xref 35. Same manual; silkscreen revision not independently verified."),
    ("BMC108","midi2cv.pdf",4,"midi2cv.pdf",38,"MIDI to CV",
     "https://www.bartonmusicalcircuits.com/midi2cv/documentation.pdf",
     "Embedded wired board, manual page 7, xref 38. Firmware is required to reproduce behavior."),
    ("MFOS-alien-screamer","mfos.pdf",1,"mfos.jpg",None,"Noise-box synth",
     "https://musicfromouterspace.com/analogsynth_new/ALIENSCREAMER/pdf/alienscreamer_schem.pdf",
     "Author's bare PCB bolted to the faceplate (pcbmount1.jpg); no independently verified fabrication revision."),
)
summ=[]
with HTTPServer(("127.0.0.1",0),Quiet) as server:
    worker=Thread(target=server.serve_forever,daemon=True);worker.start()
    try:
        a=server.server_address
        for name,manual,n,photo,xref,family,url,note in pairs:
            drawing=page_pdf(assets/manual,n)
            pic=embedded(assets/photo,xref) if xref is not None else (assets/photo).read_bytes()
            mime=Image.MIME[Image.open(BytesIO(pic)).format]
            z={"id":name,"family":family,"manual_source":url,"schematic_page":n,"physical_photo_xref":xref,
               "photo_source":url if xref is not None else "https://musicfromouterspace.com/analogsynth_new/ALIENSCREAMER/images/pcbmount1.jpg",
               "provenance_limit":note,"manual_sha256":sha((assets/manual).read_bytes()),
               "photo_dimensions":Image.open(BytesIO(pic)).size}
            for key,data,kind in (("schematic_pdf",drawing,"application/pdf"),("board_photo",pic,mime),
                                  ("schematic_pdf_1100",normalized(drawing,True),"application/pdf"),
                                  ("board_photo_1100",normalized(pic),"image/png")):
                z[key]=probe(a,data,kind)
            summ.append(z);print(name,[(k,v["intake"]["http"],v["review"]["http"],v["convert"]["http"]) for k,v in z.items() if isinstance(v,dict)],flush=True)
        production=assets/"supersynthesis"/"Production Modules"
        native=[]
        for module,rev,design in (("EG","1","EG_REV1"),("TVCA","3","TVCA_REV3"),("2OPFM","5","2OPFM_REV5")):
            folder=production/module
            path=folder/"diptrace"/(design+".dch")
            n=probe(a,path.read_bytes(),"application/octet-stream",review=False)
            doc=probe(a,(folder/(module+"_REV"+rev+"_SCHEMATIC.pdf")).read_bytes(),"application/pdf")
            native.append({"module":module,"diptrace_file":str(path.relative_to(assets/"supersynthesis")), "native_diptrace":n,"author_pdf":doc})
            print(module, n["intake"]["http"],n["convert"]["http"],doc["intake"]["http"],doc["review"]["http"],doc["convert"]["http"],flush=True)
        control=probe(a,(repo/"fixtures/kicad/high_pass.pdf").read_bytes(),"application/pdf")
        ring=(repo/"fixtures/kicad/diode_drive.xml").read_bytes()
        xml_control={"intake":call(a,"/circuit-graph",ring,"application/vnd.kicad.netlist+xml"),"sha256":sha(ring)}
    finally:
        server.shutdown();worker.join()

summary={"target_sha":subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip(),
         "super_synthesis_sha":subprocess.check_output(["git","-C",str(assets/"supersynthesis"),"rev-parse","HEAD"],text=True).strip(),
         "python": sys.version.split()[0],"pymupdf":fitz.VersionBind,"pillow":PIL.__version__,
         "visual":summ,"native_vs_pdf":native,"synthetic_pdf_control":control,"native_xml_control":xml_control}
with out_path.open("x", encoding="utf-8") as output:
    json.dump(summary, output, indent=2)
    output.write("\n")
