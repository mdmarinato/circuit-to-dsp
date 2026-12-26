"""Qualify KiCad value case with official XML/SPICE exports and Studio downloads."""

from hashlib import sha256
from http.server import HTTPServer
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from app import ConverterHandler
from circuit2dsp.converter import analyze_netlist
from circuit2vult.kicad import export_xml
from circuit2vult.validate import compare_filter
from scripts.report_rc_fidelity import FS, SAMPLES, errors, render_filter
from scripts.spice_decks import ac_responses


def fixture(source, folder, slug, label, expected=None, capacitor="100p"):
    # 100 pF keeps the 1 MΩ and 2.2 MΩ lowpass impulse short enough for
    # the existing 8,192-sample qualification; both are audibly relevant.
    design=source.replace(b'"10k"',f'"{label}"'.encode()).replace(b'"100n"',f'"{capacitor}"'.encode())
    path=folder/(slug+".kicad_sch")
    path.write_bytes(design)
    (folder/(slug+".xml")).write_bytes(export_xml(design))
    if expected is None:
        return None
    spice=folder/(slug+".cir")
    subprocess.run(["kicad-cli","sch","export","netlist","--format","spice","-o",spice,path],
                   check=True,capture_output=True,timeout=30)
    lines=[]
    ports={"/in":"in","/out":"out","gnd":"0","/gnd":"0","0":"0"}
    for line in spice.read_text().splitlines():
        if not re.match(r"^[RC]1\s",line):
            continue
        ref,one,two,value=line.split()
        if ref=="R1":
            assert value==expected,(slug,value,expected)
        elif ref=="C1":
            assert value==capacitor,(slug,value)
        lines.append(" ".join((ref,ports[one.lower()],ports[two.lower()],value)))
    assert len(lines)==2
    return "\n".join((".netlist",*lines,".end"))


def legacy_mutant(mega_deck):
    # Change only R. The tiny RC time constant puts a negligible but
    # slowly decaying pole near Nyquist; it is not certified as a match.
    old=analyze_netlist(mega_deck.replace("1Meg","1m").encode())["source"]
    impulse=np.zeros(SAMPLES)
    impulse[0]=1
    values,_=render_filter(old,impulse)
    hz=np.array([2000,9000,17000])
    analog=FS/np.pi*np.tan(np.pi*hz/FS)
    reference=ac_responses({"mega":mega_deck},analog)["mega"]
    measured=np.exp(-2j*np.pi*hz[:,None]*np.arange(SAMPLES)/FS)@values
    result=errors(measured,np.asarray(reference))
    assert result["max_gain_db"]>10,result
    return result


if __name__=="__main__":
    with TemporaryDirectory() as folder, HTTPServer(("127.0.0.1",0),ConverterHandler) as server:
        root=Path(folder)
        source=(ROOT/"fixtures/kicad/rc.kicad_sch").read_bytes()
        references={slug:fixture(source,root,slug,label,token,cap) for slug,label,token,cap in
                    (("mega","1M","1Meg","100p"),("milli","1m","1m","100u"),
                     ("embedded","2M2","2.2Meg","100p"))}
        fixture(source,root,"mismatched-unit","2uF")
        # For one owned schematic, official XML retains an excluded C1 but
        # official SPICE omits it. Never infer the absent flag from XML.
        c1=b'(lib_id "Fixture:C") (at 144.78 93.98 0) (unit 1)'
        assert source.count(c1)==1
        variant=source.replace(c1,c1+b' (exclude_from_sim yes)')
        path=root/"exclude-c1.kicad_sch"
        path.write_bytes(variant)
        xml=export_xml(variant)
        native_spice=root/"exclude-c1.cir"
        subprocess.run(["kicad-cli","sch","export","netlist","--format","spice","-o",native_spice,path],
                       check=True,capture_output=True,timeout=30)
        assert b'<comp ref="C1">' in xml and b'exclude_from_sim' not in xml
        assert not any(re.match(r"^C1\s",line) for line in native_spice.read_text().splitlines())
        # Separate explicit-declaration mutation exercises metadata when present.
        assert xml.count(b"<value>100n</value>")==1
        (root/"excluded-explicit.xml").write_bytes(xml.replace(
            b"<value>100n</value>",b'<value>100n</value><property name="exclude_from_sim"/>'))
        wrong=legacy_mutant(references["mega"])
        server_thread=Thread(target=server.serve_forever,daemon=True)
        server_thread.start()
        try:
            for base,tag in (("","root"),("/circuit2vult","submount")):
                out=root/tag
                out.mkdir()
                subprocess.run(["node",ROOT/"scripts/check_kicad_units.cjs",
                                f"http://127.0.0.1:{server.server_port}{base}/",root,out],
                               cwd=ROOT,timeout=50,check=True)
                measurements=[]
                for name,deck in references.items():
                    code=(out/(name+".vult")).read_text()
                    report=compare_filter(name,deck,code)
                    assert report.passou,(name,report.detalhes["errors"])
                    measurements.append({"case":name,"errors":report.detalhes["errors"],
                                         "vult_sha256":sha256(code.encode()).hexdigest(),
                                         "official_values":deck})
                print(json.dumps({"mount":tag,"comparisons":measurements,
                                  "caught_milli_mutant":wrong},indent=2))
        finally:
            server.shutdown()
