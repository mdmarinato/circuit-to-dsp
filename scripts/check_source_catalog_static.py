"""Fast real-browser static catalog layout/navigation gate; full Studio gate stays mandatory."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
from threading import Thread
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]

class StaticCatalogHandler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        # Exercise the same relative routes under two mounts; this serves
        # static web assets only, not the converter API or any user files.
        parsed = urlsplit(path)
        if parsed.path == "/circuit2vult":
            path = "/"
        elif parsed.path.startswith("/circuit2vult/"):
            path = parsed.path[len("/circuit2vult"):]
        return super().translate_path(path)

def main():
    handler = partial(StaticCatalogHandler, directory=str(ROOT / "web"))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            origin = f"http://127.0.0.1:{server.server_port}"
            subprocess.run(["node", str(ROOT / "scripts/check_source_catalog_browser.cjs"),
                            origin + "/source-catalog.html",
                            origin + "/circuit2vult/source-catalog.html",
                            (ROOT / "web/source-catalog.html").as_uri()],
                           cwd=ROOT, check=True, timeout=180)
            subprocess.run(["node", str(ROOT / "scripts/check_ideal_loaded_blend_browser.cjs"),
                            origin + "/ideal-loaded-blend.html",
                            origin + "/circuit2vult/ideal-loaded-blend.html",
                            (ROOT / "web/ideal-loaded-blend.html").as_uri()],
                           cwd=ROOT, check=True, timeout=180)
            subprocess.run(["node", str(ROOT / "scripts/check_ideal_balanced_coupling_browser.cjs"),
                            origin + "/ideal-balanced-coupling.html",
                            origin + "/circuit2vult/ideal-balanced-coupling.html",
                            (ROOT / "web/ideal-balanced-coupling.html").as_uri()],
                           cwd=ROOT, check=True, timeout=180)
        finally:
            server.shutdown()
            worker.join()

if __name__ == "__main__":
    main()
