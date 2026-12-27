"""Exercise scan autofill from input image to confirmed Vult download."""
from http.server import HTTPServer
from pathlib import Path
import subprocess
import sys
from threading import Thread
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from app import ConverterHandler
from circuit2dsp.converter import analyze_netlist
from scripts.check_factory_matrix import draw_forms,K


if __name__=="__main__":
    spice=(ROOT/"examples/rc_low_pass.cir").read_bytes()
    with TemporaryDirectory() as directory, HTTPServer(("127.0.0.1",0),ConverterHandler) as server:
        worker=Thread(target=server.serve_forever,daemon=True)
        worker.start()
        try:
            baseline=Path(directory)/"expected.vult"
            baseline.write_text(analyze_netlist(spice)["source"])
            for form,_,raw in list(draw_forms(K/"rc.pdf"))[1:]:
                scan=Path(directory)/("blind-drawing.pdf" if form=="raster_pdf" else "blind-drawing.jpeg")
                scan.write_bytes(raw)
                for mount in ("","/circuit2vult"):
                    subprocess.run(["node",ROOT/"scripts/check_scan_autofill.cjs",
                                    f"http://127.0.0.1:{server.server_port}{mount}/",scan,baseline],
                                   cwd=ROOT,check=True)
        finally:
            server.shutdown()
            worker.join()
