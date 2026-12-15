"""Probe both public Studio routes using a small, synthetic RC ladder."""

import json
from time import monotonic, sleep
from subprocess import CalledProcessError, check_output

HOSTS = ("https://circuit2dsp.mdmarinato.dpdns.org",
         "https://freeforge.mdmarinato.workers.dev/circuit2vult")
LADDER = b"VR1 in a 22k\nC1 a 0 10n\nR2 a out 10k\nC3 out 0 47n\nRLOAD out 0 22k\n"


def probe(url, setting):
    command = ["curl", "--fail", "--silent", "--show-error", "--max-time", "20",
               "-H", "Cache-Control: no-cache"]
    if setting:
        command.extend(["-H", "Content-Type: text/plain", "-H", f"X-Resistance-Fraction: {setting}",
                        "--data-binary", "@-"])
    body = check_output([*command, url], input=LADDER if setting else None).decode()
    if not setting:
        if "<title>Circuit2DSP " not in body or 'id="play"' not in body:
            raise ValueError("Studio page missing")
        return
    if url.endswith("/analyze"):
        model = json.loads(body)
        if not isinstance(model, dict) or not model.get("kernel") or model.get("control") != "VR1":
            raise ValueError("Compiled VR1 model missing")
        body = model.get("source")
    if not isinstance(body, str) or f"return filter_sample(x, {setting});" not in body:
        raise ValueError(f"Incorrect Vult default, expected {setting}")


def main():
    failures = 0
    for host in HOSTS:
        for route, setting in (("/", None), ("/convert", "0.5"), ("/analyze", "0.75")):
            url = host + route
            for attempt in range(2):
                start = monotonic()
                try:
                    probe(url, setting)
                except (CalledProcessError, OSError, ValueError) as error:
                    print(f"{url} failed: {error}", flush=True)
                    if attempt:
                        failures += 1
                    else:
                        sleep(3)
                else:
                    print(f"{url} OK in {monotonic() - start:.2f}s", flush=True)
                    break
    if failures:
        raise SystemExit(f"{failures} public checks failed")


if __name__ == "__main__":
    main()
