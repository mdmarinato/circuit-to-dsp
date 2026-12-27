"""Verify a user-reviewed RLC raster proposal against native circuit evidence."""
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
    base=(ROOT/"examples/series_rlc.cir").read_bytes()
    # The raster graph names the one internal port "stage"; only rename that
    # independent SPICE node to compare deterministic generated source.
    spice=base.replace(b" a ",b" stage ")
    with TemporaryDirectory() as directory,HTTPServer(("127.0.0.1",0),ConverterHandler) as server:
        worker=Thread(target=server.serve_forever,daemon=True)
        worker.start()
        try:
            baseline=Path(directory)/"expected.vult"
            baseline.write_text(analyze_netlist(spice)["source"])
            for good,bad in zip(list(draw_forms(K/"series_rlc.pdf"))[1:],
                                list(draw_forms(K/"series_rlc_joined.pdf"))[1:],strict=True):
                form,_,original=good
                suffix="pdf" if form=="raster_pdf" else "jpeg"
                image=Path(directory)/("partial-rlc."+suffix)
                image.write_bytes(original)
                broken=Path(directory)/("joined-inductor."+suffix)
                broken.write_bytes(bad[2])
                for mount in ("","/circuit2vult"):
                    subprocess.run(["node",ROOT/"scripts/check_rlc_scan_review.cjs",
                                    f"http://127.0.0.1:{server.server_port}{mount}/",image,baseline,broken],
                                   cwd=ROOT,check=True)
        finally:
            server.shutdown()
            worker.join()
