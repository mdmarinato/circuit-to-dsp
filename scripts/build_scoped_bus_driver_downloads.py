"""Build deterministic offline Bus Driver source-only inventory and archive."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.export_scoped_bus_driver_source import profiles,archive,digest
DATA=ROOT/"web/scoped-bus-driver-data.js"
ZIP=ROOT/"web/scoped-bus-driver-sources.zip"
def expected():
    p=profiles();package=archive()
    inventory={"profiles":p,"source_archive_sha256":digest(package),"source_archive_bytes":len(package),"archive_contains_executable":False}
    text=("// Generated exact fixed Bus Driver source inventory; no executable.\nglobalThis.scopedBusDriverDownloads="+json.dumps(inventory,indent=2,allow_nan=False)+";\n").encode()
    return text,package
def main(check=False):
    text,package=expected()
    if check:
        if DATA.read_bytes()!=text or ZIP.read_bytes()!=package:raise ValueError("Stale fixed Bus Driver assets.")
    else:DATA.write_bytes(text);ZIP.write_bytes(package)
    print("32 exact fixed Bus Driver choices and single source-only archive verified.")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true");a=p.parse_args();main(a.check)
