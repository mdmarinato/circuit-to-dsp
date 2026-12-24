"""Record exact CircuitJS HTTP import/export outcomes without rendering audio.

Run from the repository root with PYTHONPATH=. and the input directory argument.
The original source bytes are not shipped with this tool.
"""
import app, subprocess, sys, json, hashlib
from pathlib import Path
from http.client import HTTPConnection
from http.server import HTTPServer
from threading import Thread
from unittest.mock import patch
from circuit2vult import circuitjs_oscillator as osc
root=Path(sys.argv[1])
h=lambda b:hashlib.sha256(b).hexdigest()
frozen=json.loads((Path.cwd()/'external-holdout-meta/fx-freeze.json').read_text())
sources={c['id']:c['source_sha256'] for c in frozen['cases']}
cases=[*sources,"relaxosc"]
media_error=AssertionError("numeric-only route test forbids audio generation")
rows=[]
with patch.object(osc,"_preview",side_effect=media_error), HTTPServer(("127.0.0.1",0),app.ConverterHandler) as server:
    worker=Thread(target=server.serve_forever,daemon=True)
    worker.start()
    def req(path, raw, mime):
        with_connection=HTTPConnection(*server.server_address,timeout=8)
        try:
            with_connection.request('POST',path,raw,{'Content-Type':mime})
            response=with_connection.getresponse()
            return response.status,response.read()
        finally: with_connection.close()
    try:
        for name in cases:
            raw=(root/(name+".txt")).read_bytes()
            if name in sources: assert h(raw)==sources[name]
            else:
                git_blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
                assert git_blob=='98954b6a7f198fa3cb5fb29c2af7c093647e95cf'
            ctz=subprocess.run(["node","-e","process.stdout.write(require('lz-string').compressToEncodedURIComponent(require('fs').readFileSync(0,'utf8')))"],input=raw,check=True,capture_output=True).stdout
            for mount in ("","/circuit2vult"):
                for kind,mime,buf in (("plain","text/plain",raw),("typed","application/vnd.circuitjs.text",raw),("ctz","application/vnd.circuitjs.ctz",ctz)):
                    status,b=req(mount+"/circuit-graph",buf,mime)
                    row=dict(case=name,mount=mount or '/',kind=kind,status=status,source_sha256=h(raw),request_sha256=h(buf))
                    if status==200:
                        result=json.loads(b)
                        assert set(result)=={'graph','netlist','pages'},set(result)
                        st,v=req(mount+"/convert",result['netlist'].encode(),'text/plain')
                        assert st==200,v
                        row.update(graph_sha256=h(b),vult_sha256=h(v),convert_status=st)
                    else:
                        assert status==422,b
                        row["message"]=b.decode()
                    if kind!="plain":
                        direct, refused=req(mount+"/convert",buf,mime)
                        assert direct==422,refused
                        row['direct_convert_status']=direct
                    rows.append(row)
    finally:
        server.shutdown()
        worker.join()
print(json.dumps({'tested_commit':subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),'rows':rows},indent=2))
