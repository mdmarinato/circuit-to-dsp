"""Build the offline instrument from the reference schematic."""
import argparse
from hashlib import sha256
from html import escape
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.converter import analyze


def build(compiler, *, check=False):
    schematic = ROOT / "examples/monotron_DELAY_sch.pdf"
    pdf = schematic.read_bytes()
    result = analyze(schematic)
    source = result["source"]
    if source != (ROOT / "web/references/monotron_delay.vult").read_text():
        raise ValueError("Reference PDF and Studio instrument sources differ.")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "Player.vult"
        path.write_text(source)
        kernel = subprocess.check_output([compiler, "-jscode", str(path)], text=True)
    kernel = "\n".join(line.rstrip() for line in kernel.splitlines()) + "\n"
    if "this.Player_instrument = function(" not in kernel:
        raise RuntimeError("vultc did not emit the instrument entry point")
    page = (ROOT / "web/lab.html.in").read_text()
    for token, value in {
        "EVIDENCE": escape("\n".join(result["evidence"])),
        "SOURCE": escape(source),
        "KERNEL": kernel,
        "PDF_HASH": sha256(pdf).hexdigest(),
        "SOURCE_HASH": sha256(source.encode()).hexdigest(),
        "JS_HASH": sha256(kernel.encode()).hexdigest(),
    }.items():
        page = page.replace(f"@@{token}@@", value)
    output = ROOT / "web/monotron.html"
    if check:
        if not output.is_file() or output.read_bytes() != page.encode("utf-8"):
            raise SystemExit("monotron.html differs from the generated lab. Run scripts/build_lab.py to rebuild it.")
        print("monotron.html matches the generated lab.")
    else:
        output.write_text(page, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", default="vultc")
    parser.add_argument("--check", action="store_true", help="Compare with the tracked lab without writing it.")
    args = parser.parse_args()
    build(args.compiler, check=args.check)
