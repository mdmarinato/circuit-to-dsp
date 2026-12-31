"""Exercise hosted schematic inspection, AC export and the pinned Monotron audit."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from scripts.check_public import HOSTS
from scripts.review_ac import ac_template
from test_sketch import divider


def fetch(url, data=None, mime=None):
    headers = {
        "Cache-Control": "no-cache",
        "User-Agent": "Circuit2DSP-Deployment-Check/1.0 (+https://github.com/mdmarinato/circuit2dsp)",
    }
    if mime:
        headers["Content-Type"] = mime
    request = Request(url, data=data, headers=headers)
    try:
        with urlopen(request, timeout=65) as response:
            return response.read()
    except HTTPError as error:
        with error:
            raise ValueError(f"{request.get_method()} {url} returned HTTP {error.code}.") from error
    except URLError as error:
        raise ValueError(f"{request.get_method()} {url} failed: {error.reason}") from error


def check_source_catalog(host):
    """Verify the exact deployed read-only catalog and local enhancement."""
    studio = fetch(host + "/")
    if b'href="source-catalog.html"' not in studio:
        raise ValueError(f"Source catalog link missing on {host}")
    for name in ("source-catalog.html", "source-catalog-filter.js"):
        if fetch(host + "/" + name) != (ROOT / "web" / name).read_bytes():
            raise ValueError(f"Unexpected source catalog asset {name} on {host}")


def check(host):
    version = json.loads((ROOT / "package.json").read_text())["version"]
    if f"<title>Circuit2DSP {version} ·" not in fetch(host + "/").decode():
        raise ValueError(f"Expected Studio {version} on {host}")
    for name in ("music.js", "performance.js", "music-worklet.js", "dsp-core.js", "drawing-editor.js"):
        if fetch(host + "/" + name) != (ROOT / "web" / name).read_bytes():
            raise ValueError(f"Unexpected Studio asset {name} on {host}")
    check_source_catalog(host)
    audit = json.loads(fetch(host + "/studio/monotron-audit"))
    if "C21 series out 3300p" not in (audit.get("netlist") or "").splitlines():
        raise ValueError("The Monotron reference audit did not recover C21.")
    if fetch(host + "/studio/monotron-crop") != (ROOT / "fixtures/monotron/r71-c21.png").read_bytes():
        raise ValueError("Unexpected Monotron audit crop.")

    # The same 1 V / 100 ohm divider used in the Studio regression.
    output = BytesIO()
    divider().save(output, format="PNG")
    image = output.getvalue()
    report = json.loads(fetch(host + "/schematic-review?page=1", image, "image/png"))
    review = ac_template(report)
    if review["sha256"] != sha256(image).hexdigest() or set(review["parts"]) != {"1", "2", "3"}:
        raise ValueError("Unexpected divider inspection.")
    review.update(ground="W2", output="W3", phase_deg=0, frequency_hz=1000, confirmed=True)
    review["parts"]["1"].update(name="V1", first="W1", value=1)
    review["parts"]["2"].update(name="R1", value=100)
    review["parts"]["3"].update(name="R2", value=100)
    packet = json.dumps(review).encode()
    mime = f"application/octet-stream; review-bytes={len(packet)}"
    result = json.loads(fetch(host + "/schematic-ac", packet + image, mime))
    if (
        result["sha256"] != review["sha256"]
        or result["output_volts"] != [0.5, 0.0]
        or len(result["analog_hz"]) != 7
        or "fun filter_sample" not in result["vult"]
    ):
        raise ValueError("AC export did not return the verified half-voltage divider.")
    print(f"{host} verified Studio {version}, Monotron audit and 0.5 V AC divider export.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--public", action="store_true", help="Check both public hosts instead of loopback."
    )
    args = parser.parse_args(argv)
    failures = []
    for host in HOSTS if args.public else ("http://127.0.0.1:3010/circuit2vult",):
        try:
            check(host)
        except (OSError, ValueError, KeyError) as error:
            failures.append(f"{host} check failed: {error}")
    if failures:
        if args.public:
            failures.append("Public verification failed. Check loopback before considering a restart.")
        raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    main()
