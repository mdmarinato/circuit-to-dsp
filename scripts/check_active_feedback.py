"""Exercise the Sallen-Key feedback controls via the real Studio."""
from http.server import HTTPServer
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from app import ConverterHandler
from scripts.check_factory_matrix import draw_forms,K


if __name__=="__main__":
    with TemporaryDirectory() as directory,HTTPServer(("127.0.0.1",0),ConverterHandler) as server:
        worker=Thread(target=server.serve_forever,daemon=True)
        worker.start()
        try:
            for normal,swapped in zip(list(draw_forms(K/"sallen_key.pdf"))[1:],
                                      list(draw_forms(K/"sallen_key_swapped.pdf"))[1:],strict=True):
                suffix="pdf" if normal[0]=="raster_pdf" else "jpeg"
                files=[Path(directory)/f"blind-{i}.{suffix}" for i in range(2)]
                for file,(_,_,data) in zip(files,(normal,swapped),strict=True):
                    file.write_bytes(data)
                for mount in ("","/circuit2vult"):
                    subprocess.run(["node",ROOT/"scripts/check_active_feedback.cjs",
                                    f"http://127.0.0.1:{server.server_port}{mount}/",*files],
                                   cwd=ROOT,check=True)
        finally:
            server.shutdown()
            worker.join()
