"""Measure Circuit2DSP coverage without counting review-only output as conversion."""
import argparse
import base64
from collections import Counter
import hashlib
from http.client import HTTPConnection
from http.server import HTTPServer
from io import BytesIO
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import quote
import wave

import pypdfium2

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from app import ConverterHandler
from xml.etree import ElementTree as ET

from scripts.check_kicad_pins import compare,export_orcad
from scripts.check_kicad_spice_browser import official_spice_export
from circuit2vult.kicad import export_xml
from circuit2dsp.circuit_graph import parse_text_netlist
from scripts.review_raster_rc import propose_scan

F=ROOT/"fixtures/factory"
K=ROOT/"fixtures/kicad"
DIRECT=(
    ("synth","schmitt-oscillator.cir","generated_schmitt",b"100n",b"150n",
     b"S1 square 0 ramp 0",b"S1 square 0 square 0","frequency_hz",2/3),
    ("compressor","feedforward-compressor.cir","generated_compressor",b"/80000",b"/160000",
     b"Bcharge 0 env",b"Bcharge env 0","release_ms",2),
    ("drive","antiparallel-drive.cir","generated_drive",b"4.7k",b"10k",
     b"Dlo 0 out",b"Dlo out 0","resistance_ohms",10/4.7),
    ("leveler","two-reservoir-leveler.cir","generated_leveler",b"650k",b"1meg",
     b"Rslow rect slow",b"Rslow fast slow","slow_ms",1000/650),
    ("timer_pair","two-timer-oscillator.cir","generated_timer_pair",b"50k",b"20k",
     b"pulse_timing clock out",b"pulse_timing timing out","frequency_hz",2),
)
# Two filters from each of the RC and higher-order groups, matched across input formats.
DRAWINGS=(
    ("rc","rc"),
    ("rc","high_pass"),
    ("rlc","series_rlc"),
    ("active","sallen_key"),
)


def post(server,data,mime,route="/circuit-graph",headers=None):
    conn=HTTPConnection(*server.server_address,timeout=90)
    try:
        conn.request("POST",route,data,{"Content-Type":mime,"X-PDF-Intake":"1",**(headers or {})})
        response=conn.getresponse()
        body=response.read()
        content=response.headers.get_content_type()
        return response.status,body,json.loads(body) if content=="application/json" else {}
    finally:
        conn.close()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked_assets(record,data,tmp):
    assert record["source_sha256"]==digest(data)
    for value,expected in (("wav","wav_sha256"),("dry_wav","dry_wav_sha256")):
        if value not in record:
            continue
        audio=base64.b64decode(record[value],validate=True)
        assert digest(audio)==record[expected]
        with wave.open(BytesIO(audio),"rb") as handle:
            assert handle.getnframes()==round(record["duration_s"]*record["sample_rate_hz"])
            assert handle.getnchannels()==1 and handle.getsampwidth()==2
            assert handle.getframerate()==record["sample_rate_hz"]
            assert any(handle.readframes(handle.getnframes()))
    for field,sha in (("c_source","c_sha256"),("voice_c_source","voice_c_sha256")):
        if field not in record:
            continue
        code=record[field].encode("ascii")
        assert digest(code)==record[sha]
        c_path=tmp/(field+".c")
        c_path.write_bytes(code)
        subprocess.run([os.environ.get("CC","cc"),"-std=c99","-Wall","-Wextra","-Werror",
                        "-pedantic","-fsyntax-only",str(c_path)],check=True)


def draw_forms(path):
    # Use the same owned vector page for each representation. The JPEG is
    # a re-encoding of rendered pixels, not a picture taken with a camera.
    owned=path.read_bytes()
    doc=pypdfium2.PdfDocument(owned)
    page=doc[0]
    bitmap=page.render(scale=2)
    image=bitmap.to_pil().convert("RGB").copy()
    bitmap.close()
    page.close()
    doc.close()
    yield "vector_pdf","application/pdf",owned
    for label,format,mime in (("raster_pdf","PDF","application/pdf"),
                              ("jpeg_surrogate","JPEG","image/jpeg")):
        sink=BytesIO()
        if format=="PDF":
            image.save(sink,format,resolution=144,creationDate=None,modDate=None)
        else:
            image.save(sink,format,quality=82)
        yield label,mime,sink.getvalue()


def no_dsp(r):
    return not any(k in r for k in ("source","kernel","netlist","c_source","wav"))


def row(family,case,form,data,status,stage,**evidence):
    return dict(family=family,case=case,form=form,input_sha256=digest(data),status=status,
                highest_evidenced_stage=stage,**evidence)


def compare_unique_partial_routes(parts, reference):
    """Compare pin partitions for distinct symbol types, without filling OCR."""
    by_kind={ref[0]:ref for ref in reference}
    if (len(parts)!=len(reference) or len(by_kind)!=len(reference) or
            {part["kind"] for part in parts}!=by_kind.keys()):
        return None
    forward={"IN":"in","OUT":"out","GND":"0"}
    reverse={node:port for port,node in forward.items()}
    routes=0
    for part in parts:
        pinmap=reference[by_kind[part["kind"]]][1]
        if len(pinmap)!=2 or len(part["pins"])!=2:
            return None
        for i,pin in enumerate(part["pins"],1):
            paths=pin["candidate_paths"]
            if pin.get("gap_samples") or len(paths)!=1:
                return None
            port=pinmap[str(i)].removeprefix("/")
            if port=="0":
                port="GND"
            node=paths[0]["net"]
            if forward.setdefault(port,node)!=node or reverse.setdefault(node,port)!=port:
                return None
            routes+=1
    return routes


def probe_raster(data,form,reference,tmp,case):
    try:
        import cv2
    except ImportError:
        return {"stage":"not_run","reason":"OpenCV unavailable; install requirements-review.txt."}
    if not shutil.which("tesseract"):
        return {"stage":"not_run","reason":"Tesseract executable unavailable."}
    suffix=".pdf" if form=="raster_pdf" else ".jpeg"
    image=tmp/(case+suffix)
    image.write_bytes(data)
    try:
        report=propose_scan(image,{"automatic":True,"pdf_sha256":digest(data)})
    except ValueError as error:
        return {"stage":"draft_unavailable","reason":str(error)}
    draft=report.get("draft_review")
    if not draft:
        components=report.get("components",[])
        routes=compare_unique_partial_routes(components,reference)
        if routes is not None:
            empty=[part["kind"]+" "+field for part in components for field in ("id","value")
                   if part["fields"][field]["candidate"] is None]
            return {"stage":"pin_match_fields_require_review","pin_contacts":routes,
                    "unread_fields":empty,"exported":False}
        return {"stage":"draft_unavailable","reason":"No checked draft or complete matched routes."}
    lines=[" ".join((part["id"],part["pins"][0]["net"],part["pins"][1]["net"],part["value"]))
           for part in draft["components"]]
    try:
        compare(parse_text_netlist("\n".join(lines)),reference)
    except ValueError as error:
        return {"stage":"draft_mismatch","reason":str(error)}
    return {"stage":"pin_and_value_match_only","exported":False,"opencv_version":cv2.__version__}


def run(server,tmp,probe=False,verify_vult=False):
    rows=[]
    for family,file,kind,before,after,valid,invalid,parameter,ratio in DIRECT:
        original=(F/file).read_bytes()
        assert before in original and valid in original
        controls={"nominal":original,
                  "blind_value_variant":b"Unlabelled circuit used for a coverage test\n"+
                      original.split(b"\n",1)[1].replace(before,after),
                  "bad_connection":original.replace(valid,invalid)}
        model=None
        for case,data in controls.items():
            status,body,record=post(server,data,"text/plain")
            if case=="bad_connection":
                assert status==422 and no_dsp(record),(body,record)
                rows.append(row(family,case,"spice",data,status,"rejected"))
                continue
            assert status==200 and record["kind"]==kind,body[:100]
            checked_assets(record,data,tmp)
            if case=="nominal":
                model=record
            else:
                assert abs(record[parameter]/model[parameter]-ratio)<1e-9
                assert record["c_sha256"]!=model["c_sha256"]
                assert record["wav_sha256"]!=model["wav_sha256"]
            rows.append(row(family,case,"spice",data,status,"wav_plus_c99",
                            effect_parameter={parameter:record[parameter]}, artifact_check="WAV and C99 verified"))
    # A distinct intake path that already generated the same verified drive.
    schematic=(K/"diode_drive.kicad_sch").read_bytes()
    xml=export_xml(schematic)
    ref=export_orcad(schematic)
    status,_,record=post(server,xml,"application/vnd.kicad.netlist+xml")
    assert status==200 and record["kind"]=="generated_drive"
    assert record["native_pin_nets"]=={r:pins for r,(_,pins) in ref.items()}
    assert record["translated_netlist_sha256"]==digest(record["translated_netlist"].encode())
    checked_assets(record,xml,tmp)
    rows.append(row("drive","annotated","kicad_xml",xml,status,"wav_plus_c99",
                    pin_contacts=sum(len(pins) for _,pins in ref.values()), oracle="KiCad OrCAD export"))
    xml_variant=xml.replace(b">1.8</field>",b">9</field>",1)
    status,_,record=post(server,xml_variant,"application/vnd.kicad.netlist+xml")
    assert status==200 and no_dsp(record) and "native_topology" in record
    rows.append(row("drive","conflicting_model","kicad_xml",xml_variant,status,"topology_only"))
    # Same timer topology from an actual KiCad export. Refuse a wrong reset
    # and keep otherwise identical unmarked XML at inspection only.
    schematic=(K/"two_timer.kicad_sch").read_bytes()
    xml=export_xml(schematic)
    ref=export_orcad(schematic,timer_pair=True)
    status,_,record=post(server,xml,"application/vnd.kicad.netlist+xml")
    assert status==200 and record["kind"]=="generated_timer_pair"
    assert record["native_pin_nets"]=={r:pins for r,(_,pins) in ref.items()}
    assert record["translated_netlist_sha256"]==digest(record["translated_netlist"].encode())
    nominal=next(x for x in rows if x["family"]=="timer_pair" and x["case"]=="nominal")
    assert record["frequency_hz"]==nominal["effect_parameter"]["frequency_hz"]
    checked_assets(record,xml,tmp)
    rows.append(row("timer_pair","annotated","kicad_xml",xml,status,"wav_plus_c99",
                    pin_contacts=sum(len(pins) for _,pins in ref.values()), oracle="KiCad OrCAD export"))
    root=ET.fromstring(xml)
    high,ground=(root.find(f"nets/net[@name='/{pin}']") for pin in ("vcc","GND"))
    reset=high.find("node[@ref='U2'][@pin='5']")
    high.remove(reset)
    ground.append(reset)
    bad=ET.tostring(root,encoding="utf-8")
    status,_,record=post(server,bad,"application/vnd.kicad.netlist+xml")
    assert status==422 and no_dsp(record)
    rows.append(row("timer_pair","miswired_reset","kicad_xml",bad,status,"rejected"))
    root=ET.fromstring(xml)
    for parent in root.iter():
        for entry in list(parent):
            if entry.get("name")=="C2DSP_TIMER":
                parent.remove(entry)
    plain=ET.tostring(root,encoding="utf-8")
    status,_,record=post(server,plain,"application/vnd.kicad.netlist+xml")
    assert status==200 and no_dsp(record) and "native_topology" in record
    rows.append(row("timer_pair","unannotated","kicad_xml",plain,status,"topology_only"))
    for case in ("rheostat_series","rheostat_load","pot_divider","pot_open"):
        schematic=(K/f"rc_ladder_{case}.kicad_sch").read_bytes()
        xml=export_xml(schematic)
        status,_,record=post(server,xml,"application/vnd.kicad.netlist+xml")
        assert status==200 and record["native_topology"]["source_sha256"]==digest(xml)
        if case.startswith("pot_"):
            assert no_dsp(record)
            rows.append(row("rheostat",case,"kicad_xml",xml,status,"topology_only"))
            continue
        reference=export_orcad(schematic)
        compare(record["graph"],reference,native=True)
        source=record["netlist"].encode()
        export,code,_=post(server,source,"text/plain","/convert")
        assert export==200 and b"val fraction" in code
        rows.append(row("rheostat",case,"kicad_xml",xml,status,"vult_source",
                        pin_contacts=sum(len(pins) for _,pins in reference.values()),
                        oracle="KiCad OrCAD export",vult_sha256=digest(code)))
    native=export_xml((K/"rc.kicad_sch").read_bytes())
    renamed=native.replace(b'name="/IN"',b'name="/AUDIO_IN"').replace(
        b'name="/OUT"',b'name="/AUDIO_OUT"').replace(b'name="/GND"',b'name="/AGND"')
    bindings={"in":"/AUDIO_IN","out":"/AUDIO_OUT","return":"/AGND"}
    mime="application/vnd.kicad.netlist+xml"
    status,_,offer=post(server,renamed,mime)
    assert status==200 and no_dsp(offer) and set(offer["port_binding_required"]["nets"])==set(bindings.values())
    rows.append(row("native_ports","before_confirmation","kicad_xml",renamed,status,"port_selection_only"))
    proof={"source_sha256":digest(renamed),"bindings":bindings}
    header=quote(json.dumps({"source_sha256":proof["source_sha256"],**bindings}),safe="")
    status,_,bound=post(server,renamed,mime,headers={"X-KiCad-Ports":header})
    baseline,_,canonical=post(server,native,mime)
    assert baseline==status==200 and bound["netlist"]==canonical["netlist"]
    assert bound["graph"]["native_ports"]==proof
    code_status,code,_=post(server,bound["netlist"].encode(),"text/plain","/convert")
    assert code_status==200 and b"filter_sample" in code
    rows.append(row("native_ports","explicit_confirmation","kicad_xml",renamed,status,"vult_source",
                    ports=bindings,vult_sha256=digest(code)))
    for stem in ("rc","high_pass","series_rlc","sallen_key","diode_ac_coupled"):
        filename=tmp/f"spice-export-{stem}.cir"
        official_spice_export(stem,filename)
        original=filename.read_bytes()
        status,body,record=post(server,original,"text/plain")
        if stem in ("sallen_key","diode_ac_coupled"):
            assert status==422 and no_dsp(record) and b"Use KiCad XML" in body
            rows.append(row("kicad_style_spice",stem,"kicad_spice",original,status,"rejected"))
            continue
        assert status==200 and record["graph"]["native_spice"]["source_sha256"]==digest(original)
        reference=export_orcad((K/f"{stem}.kicad_sch").read_bytes())
        compare(record["graph"],reference)
        export,code,_=post(server,original,"text/plain","/convert")
        assert export==200 and b"filter_sample" in code
        rows.append(row("kicad_style_spice",stem,"kicad_spice",original,status,"vult_source",
                        oracle="KiCad OrCAD export",vult_sha256=digest(code)))
    # Equal sample counts and exact underlying circuits for all three drawing forms.
    for family,stem in DRAWINGS:
        native=(K/(stem+".kicad_sch")).read_bytes()
        reference=export_orcad(native)
        for form,mime,data in draw_forms(K/(stem+".pdf")):
            status,body,record=post(server,data,mime)
            if form=="vector_pdf":
                assert status==200 and "graph" in record and "message" not in record,(stem,body[:240])
                compare(record["graph"],reference)
                export,code,_=post(server,data,mime,"/convert")
                assert export==200 and b"filter_sample" in code,(stem,export,code[:240])
                verification={}
                if verify_vult:
                    vst,problem,built=post(server,data,mime,"/analyze")
                    assert vst==200 and "this.Circuit_filter_sample = function(" in built.get("kernel",""),problem[:400]
                    assert digest(built["source"].encode())==digest(code)
                    verification={"vult_compiled":True,"kernel_sha256":digest(built["kernel"].encode())}
                rows.append(row(family,stem,form,data,status,"vult_source",
                                pin_contacts=sum(len(p) for _,p in reference.values()),
                                oracle="KiCad OrCAD export",vult_sha256=digest(code),**verification))
            else:
                assert status==422 and no_dsp(record) and "review" in record,(stem,body[:240])
                assert record["review"]["pdf_sha256"]==digest(data)
                deny,_,_=post(server,data,mime,"/convert")
                assert deny==422
                sidecar={"local_ocr_probe":probe_raster(data,form,reference,tmp,stem)} if probe else {}
                rows.append(row(family,stem,form,data,status,"review_only",
                                export_without_confirmation="denied",**sidecar))
    for form,mime,data in draw_forms(K/"high_pass_open.pdf"):
        status,body,record=post(server,data,mime)
        assert status==422 and no_dsp(record),(form,body[:220])
        deny,_,_=post(server,data,mime,"/convert")
        assert deny==422
        rows.append(row("rc","open_pin",form,data,status,
                        "review_only" if "review" in record else "rejected"))
    return rows


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report",type=Path,required=True)
    parser.add_argument("--probe-raster",action="store_true",
                        help="also score local OCR drafts against native pins, without export")
    parser.add_argument("--verify-vult",action="store_true",help="also compile vector outputs with the locked Vult toolchain")
    args=parser.parse_args()
    if args.report.exists():
        parser.error("Choose a new report path.")
    with TemporaryDirectory() as d,HTTPServer(("127.0.0.1",0),ConverterHandler) as server:
        # Keep server logs off stdout, where the summary is emitted.
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            rows=run(server,Path(d),args.probe_raster,args.verify_vult)
        finally:
            server.shutdown()
            thread.join()
    summary={}
    for r in rows:
        summary.setdefault(r["form"],Counter())[r["highest_evidenced_stage"]]+=1
    report=dict(schema_version=1,scope="repository-owned case matrix; no camera photos, no physical hardware",
                methodology="HTTP upload and export; WAV structural/hash/C syntax checks; native pin oracle; no browser claim",
                summary=summary, rows=rows)
    with args.report.open("x") as file:
        json.dump(report,file,indent=2)
    print(json.dumps(summary,indent=2))
