# Circuit2DSP

Inspect schematics, audition circuits and export Vult DSP. Start with a built-in filter or upload a schematic to inspect its connections and hear how component values affect the output.

[Open Circuit2DSP](https://circuit2dsp.mdmarinato.dpdns.org/) · [Download the latest release](https://github.com/mdmarinato/circuit-to-vult/releases/latest) · [Project status](docs/project.md)

**Choose a version.** The instructions below describe `main`. The hosted Studio is deployed separately. The latest packaged release is [v0.3.1](https://github.com/mdmarinato/circuit-to-vult/releases/tag/v0.3.1). Run locally for the new test log and component audit.

## Quick start

1. Open Circuit2DSP and pick an example or choose **Convert circuit**. A successful conversion opens **Vult source**. The Barton catalog opens playable examples. The BMC011 manual or a compatible color scan produces a SPICE download, Vult and an audio preview.
2. Change a component value and click **Listen**. Click a node to move the listening probe.
3. Open **Vult source** to generate code for the circuit output. If automatic conversion needs help with a scan, open **Manual review**, mark the region and anchors, review the values and paths, then choose **Load circuit and export Vult**. [Scan review guide](docs/project.md#reviewed-rc-netlist)

| Supported input | Try it |
| --- | --- |
| Vector schematics | [RC](examples/vector_rc.pdf) · [Series RLC](fixtures/kicad/series_rlc.pdf) · [Sallen-Key](fixtures/kicad/sallen_key.pdf) |
| Netlist text (`.txt`, `.netlist`, `.cir`, `.net`, `.sp`, `.spice`), Markdown and PDFs with selectable netlist text | [Text netlist](examples/loaded_rc.cir) · [PDF netlist](examples/loaded_rc_multipage.pdf) |
| Reviewed RC scans in PDF, PNG, JPG/JPEG or still GIF | [Low-pass](fixtures/raster/low_pass_scan.pdf) · [High-pass](fixtures/raster/high_pass_scan.pdf) |
| Audited BMC011 PDF and compatible color scans | [Wave Animator manual](https://www.bartonmusicalcircuits.com/saw/documentation.pdf) · [Module README and validation](database/circuits/bmc011/README.md) |

Files can be up to 10 MB. PDFs are limited to 20 pages and standalone images to 20 megapixels. Markdown can contain one fenced `spice` or `netlist` block, or one `.netlist … .end` block. Convert a board photo using its matching schematic or a verified netlist. Low-resolution schematics may need a clearer source or manual review. [Tested scan conditions](docs/project.md#degraded-scan-benchmark) · [Optional local OCR fallback](docs/project.md#low-resolution-ocr-fallback)

## Audit a circuit on main

1. Choose **RC low-pass**, set **Input** to **sine** and select **OUT** as the listening probe. Check the connections and original values in **Component audit**.
2. Choose **Capture run** in **Test log**. Change R1, keep the pitch and probe fixed, then capture again. Compare RMS and peak voltage across the two rows.
3. Choose **Export JSON** before reloading. Each entry includes a UTC timestamp, stimulus, probe, sample rate, component values, netlist and any generated Vult source. Keep the original schematic and Git revision alongside the log.

Each run measures 4,096 browser simulation samples before volume and clipping. The probe can differ from the circuit output used for Vult. The log records `independent_comparison: "not_run"`. Use [automated comparisons](docs/project.md#verify-and-rebuild) for supported models and the [hardware protocol](docs/physical-validation.md) for physical measurements.

## Run locally

Use Python 3.12 and Node.js 22 or newer. The reference setup is Debian 13 x86-64.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
npm ci --omit=dev
python app.py
```

Open **http://127.0.0.1:3000/**. For scan proposals, also install Tesseract and `requirements-review.txt`. [Local checks and dependencies](docs/project.md#verify-and-rebuild)

## Releases and reference tests

[Release v0.3.1](https://github.com/mdmarinato/circuit-to-vult/releases/tag/v0.3.1) provides `circuit2vult-0.3.1.tar.gz`, `poc-00.html` and `SHA256SUMS.txt`. Download the three files into one directory and run `sha256sum -c SHA256SUMS.txt`. Open `poc-00.html` for the standalone Monotron Delay behavioral player. See the [POC 00 audit scope](docs/project.md#korg-monotron-delay) and [release workflow](.github/workflows/release.yml).

**Reference tests** also includes the Falstad relaxation oscillator with both simulated output traces and a downloadable Vult model. [Oscillator comparison](docs/project.md#falstad-relaxation-oscillator)

## Repository layout

| Path | Contents |
| --- | --- |
| [`app.py`](app.py) and [`web/`](web/) | Studio HTTP server and browser code |
| [`converter.py`](converter.py) | Conversion entry points used by the Studio |
| [`circuit2vult/`](circuit2vult/) | Experimental staged schematic conversion CLI |
| [`database/`](database/) | Schematic source catalog, audits and references |
| [`examples/`](examples/) and [`fixtures/`](fixtures/) | Sample inputs and regression cases |
| [`scripts/`](scripts/) and [`tests/`](tests/) | Build, audit and test tools |

[Contributing](CONTRIBUTING.md) · [Project status and benchmarks](docs/project.md) · [Rebuild and test](docs/project.md#verify-and-rebuild) · [Conversion and validation plan](docs/roadmap.md)

## Attribution and use

The online Studio runs on the Oracle VPS used by **freeforge**. The freeforge Cloudflare Worker forwards Studio requests through a Cloudflare Tunnel to that VPS. [freeforge](https://github.com/mdmarinato/freeforge) · [VPS setup and troubleshooting](https://github.com/mdmarinato/freeforge/blob/main/guides/stack.md) · [Studio deployment record](docs/project.md#deployment-history)

The original code uses the MIT license. Vult, dependencies and reference schematics retain their own terms. [License](LICENSE) · [Vult by Leonardo Laguna Ruiz](https://www.vult-dsp.com/) · [Dependency licenses](docs/project.md#dependency-licenses)
