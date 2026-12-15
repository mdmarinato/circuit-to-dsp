# Circuit2DSP

Inspect schematics, audition circuits and export Vult DSP. Start with a built-in filter or upload a schematic to inspect its connections and hear how component values affect the output.

[Open Circuit2DSP](https://circuit2dsp.mdmarinato.dpdns.org/) · [Download the latest release](https://github.com/mdmarinato/circuit2dsp/releases/latest) · [Project status](docs/project.md)

**Version 0.3.2** by **mdmarinato** · [Release notes](RELEASE.md) · [Studio guide](docs/studio.md) · [Documentation](docs/README.md)

The hosted Studio is deployed separately. Open **Circuit library** to check the running version.

## Quick start

1. Choose a category in **Circuit library** or search by name or designer. Select any of the 11 entries to switch circuits in the same workspace. To use your own schematic, choose **Convert circuit**. A successful conversion opens **Vult source**. The BMC011 manual or a compatible color scan produces a SPICE download, Vult and an audio preview.
2. Click **Listen**. On editable circuits, change a component value or click a node to move the probe. For the oscillator and Wave Animator, open **Validation** to inspect the reference results.
3. Open **Vult source** to inspect supported models. Try **RC ladder with potentiometer** to export a model with an adjustable resistance. If automatic conversion needs help with a scan, open **Manual review**, mark the region and anchors, review the values and paths, then choose **Load circuit and export Vult**. [Scan review guide](docs/project.md#reviewed-rc-netlist)

| Supported input | Try it |
| --- | --- |
| Vector schematics | [RC](examples/vector_rc.pdf) · [Series RLC](fixtures/kicad/series_rlc.pdf) · [Sallen-Key](fixtures/kicad/sallen_key.pdf) |
| Netlist text (`.txt`, `.netlist`, `.cir`, `.net`, `.sp`, `.spice`), Markdown and PDFs with selectable netlist text | [Text netlist](examples/loaded_rc.cir) · [PDF netlist](examples/loaded_rc_multipage.pdf) |
| Reviewed RC scans in PDF, PNG, JPG/JPEG or still GIF | [Low-pass](fixtures/raster/low_pass_scan.pdf) · [High-pass](fixtures/raster/high_pass_scan.pdf) |
| Audited BMC011 PDF and compatible color scans | [Wave Animator manual](https://www.bartonmusicalcircuits.com/saw/documentation.pdf) · [Module README and validation](database/circuits/bmc011/README.md) |

Files can be up to 10 MB. PDFs are limited to 20 pages and standalone images to 20 megapixels. Markdown can contain one fenced `spice` or `netlist` block, or one `.netlist … .end` block. Convert a board photo using its matching schematic or a verified netlist. Low-resolution schematics may need a clearer source or manual review. [Tested scan conditions](docs/project.md#degraded-scan-benchmark) · [Optional local OCR fallback](docs/project.md#low-resolution-ocr-fallback)

## Audit a circuit

1. Select **RC low-pass**, choose **sine** and listen at **OUT**. Check the original parts in **Inspector → Components**.
2. Choose **Validation → Run validation** and **Capture run**. Inspect gain, phase and the −3 dB crossing in **Measurements**.
3. Change R1. In **Compare**, select **Original vs modified**, choose **Prepare audio** and switch between **Listen A**, **Listen B** and **Difference**.
4. Capture again. Compare the two rows in **Test history** or download the full session with **Export report**. Reloading clears the history.

Nine circuits include ngspice measurements for 15 configurations. On either RC ladder, use [Signal path](docs/studio.md#switch-the-signal-path) to change the output capacitor or disconnect the load. Other supported settings can still be checked against compiled Vult. Hardware comparisons require a paired recording and calibration. [Measurement methods, limits and exports](docs/studio.md) · [Hardware protocol](docs/physical-validation.md)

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

[Release v0.3.2](https://github.com/mdmarinato/circuit2dsp/releases/tag/v0.3.2) provides `circuit2dsp-0.3.2.tar.gz`, `poc-00.html` and `SHA256SUMS.txt`. Download the three files into one directory and run `sha256sum -c SHA256SUMS.txt`. Open `poc-00.html` for the standalone Monotron Delay behavioral player. See the [POC 00 audit scope](docs/project.md#korg-monotron-delay) and [release workflow](.github/workflows/release.yml).

**Circuit library** includes the Falstad relaxation oscillator with both simulated output traces and a downloadable Vult model. [Oscillator comparison](docs/project.md#falstad-relaxation-oscillator)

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
