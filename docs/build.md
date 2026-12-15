# Build and test Circuit2DSP

[Circuit2DSP](../README.md) · [Documentation](README.md)

Use Python 3.12 and Node.js 22 or newer. The reference environment is Debian 13 x86-64. Install Make, Chromium, Tesseract with English data and the ngspice shared library (`libngspice0` on Debian). From the repository root, run the following commands.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-review.txt
npm ci
make verify
```

## Verify and rebuild

Run `CIRCUIT_PREFIX=1 python scripts/check_studio.py` to check the legacy Freeforge path. Use `python .github/check-references.py` in a Git checkout to verify local documentation links.

The Circuit2DSP check requires Playwright for Node, Chromium and the ngspice shared library. Playwright is pinned in package-lock.json. Chromium defaults to `/usr/bin/chromium` and can be set with `CHROMIUM_PATH`. It compares 48 kHz impulse responses from the browser solver and compiled Vult, and checks gain and phase against ngspice for the loaded RC ladder, the three series RLC outputs, the ideal Sallen-Key model, and the isolated Korg branch. See the [48 kHz verification record](https://github.com/mdmarinato/circuit2dsp/blob/v0.1.0/PROJECT.md#circuit2dsp-verification-at-48-khz).

Run `make fidelity-report` for electrical measurements only. The default output is `build/rc-fidelity.json`. It measures 10 kΩ and 100 nF RC low-pass and high-pass filters at 48 kHz. It includes analytical responses, compiled Vult, and ngspice at nominal and bilinear-mapped frequencies. A 1% resistance mutation verifies that the comparison detects an implementation change. [Studio upload audit](testing.md#studio-upload-audit)

The CI runs the same `make verify` command. It checks the tracked lab in memory and writes the scan report to `build/degraded-scans.json` by default. Set `SCAN_REPORT` to use a different path.

To intentionally regenerate the lab, run `python scripts/build_lab.py --compiler node_modules/.bin/vultc`. The lab build regenerates the tracked `web/monotron.html` using the locked Vult compiler. It links to the official reference PDF and embeds the exact compiler input and generated JavaScript. Playback requires only the HTML and a browser.

## Experimental CLI validation

The staged CLI writes `vultgen/validation_report.json` under the output directory. A SPICE trace alone leaves the block `unverified`. The generic runner still needs a Vult testbench with matching stimuli and outputs. It exits with a nonzero status when a block lacks measurements, a comparison fails or no eligible blocks run. Only measured comparisons count toward the report totals. Use `scripts/check_studio.py` for the supported Studio models.

[Repository layout](architecture.md) · [Contributing](../.github/CONTRIBUTING.md)
