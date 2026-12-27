"""Qualify original circuit downloads and optionally rebuild the downloaded inputs."""

import argparse
from hashlib import sha256
from http.server import HTTPServer
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import ConverterHandler
from scripts.build_plugin import build


def qualify(out, dpf=None):
    with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            subprocess.run(["node", ROOT / "scripts/check_plugin_handoff.cjs",
                            f"http://127.0.0.1:{server.server_port}", out],
                           cwd=ROOT, check=True, timeout=150)
        finally:
            server.shutdown()
    if dpf:
        evidence = json.loads((out / "browser-evidence.json").read_bytes())
        rebuilt = []
        for mount, directory in zip(evidence["checks"], ("root", "prefixed"), strict=True):
            for item in mount["downloads"]:
                file = item["file"]
                if file not in {"schmitt.cir", "two-reservoir-leveler.cir"}:
                    raise ValueError("Unexpected browser download.")
                source = out / directory / file
                target = out / directory / (source.stem + "-native")
                name = build(source, dpf, target, schmitt=file == "schmitt.cir",
                             leveler=file == "two-reservoir-leveler.cir")
                info = json.loads((target / (name + ".build.json")).read_bytes())
                assert sha256(source.read_bytes()).hexdigest() == item["source_sha256"] == info["source_sha256"]
                assert sha256((target / (name + ".c")).read_bytes()).hexdigest() == (
                    item["generated_c_sha256"]) == info["generated_c99_sha256"]
                assert info["dpf_revision"] == item["dpf_revision"]
                rebuilt.append({"mount": mount["mount"], **info})
        (out / "local-build-evidence.json").write_text(json.dumps(rebuilt, indent=2) + "\n")
        print(f"{len(rebuilt)} native builds matched the browser circuit and C99 hashes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Save browser downloads in a new directory.")
    parser.add_argument("--dpf", type=Path, help="Optional pinned DPF checkout to build actual downloads.")
    args = parser.parse_args()
    if args.dpf and not args.out:
        parser.error("Provide --out to keep the optional native builds and evidence.")
    if args.out:
        qualify(args.out.resolve(), args.dpf.resolve() if args.dpf else None)
    else:
        with TemporaryDirectory() as directory:
            qualify(Path(directory) / "browser")
