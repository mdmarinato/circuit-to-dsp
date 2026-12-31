"""Compare pinned published XML and a fresh export of exact native source bytes."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.native_revision import compare_native_revisions


def verify_pair(native, published, native_sha256, published_sha256):
    a=Path(native).read_bytes()
    b=Path(published).read_bytes()
    if sha256(a).hexdigest()!=native_sha256 or sha256(b).hexdigest()!=published_sha256:
        raise ValueError("Native or published XML bytes do not match declared source identities.")
    with TemporaryDirectory() as temp:
        path=Path(temp)
        (path/"source.kicad_sch").write_bytes(a)
        run=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml",
                            "-o","fresh.xml","source.kicad_sch"],cwd=path,capture_output=True,
                           check=True,timeout=60)
        result=compare_native_revisions(b,(path/"fresh.xml").read_bytes())
    messages=(run.stdout+run.stderr).decode(errors="replace").lower()
    result["native_sha256"]=native_sha256
    result["annotation_warning"]="annotation errors" in messages
    # No private local path or source artwork copied into the receipt.
    result["export_warning_present"]="warning:" in messages
    return result


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--native",required=True,type=Path)
    p.add_argument("--published",required=True,type=Path)
    p.add_argument("--native-sha256",required=True)
    p.add_argument("--published-sha256",required=True)
    args=p.parse_args()
    print(json.dumps(verify_pair(args.native,args.published,args.native_sha256,args.published_sha256),indent=2,allow_nan=False))
