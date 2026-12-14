# Circuit2DSP project record

## Current release

Version 0.3.1 recognizes 10 of 24 OCR fields at 96 DPI and 0 of 24 at 72 DPI in the three-fixture benchmark. Across 33 cases, 12 drafts match the reference and all 11 open-pin controls withhold the draft. [Release v0.3.1](https://github.com/mdmarinato/circuit-to-vult/releases/tag/v0.3.1) · [Online Studio](https://circuit2dsp.mdmarinato.dpdns.org/) · [Benchmark details](#degraded-scan-benchmark)

## Current deployment

The [live Circuit2DSP Studio](https://circuit2dsp.mdmarinato.dpdns.org/) runs on the Oracle VPS behind a Cloudflare Tunnel. The [Freeforge Worker](https://github.com/mdmarinato/freeforge) routes Studio and API requests to the tunnel. Existing bookmarks and API clients can continue to use the [legacy address](https://freeforge.mdmarinato.workers.dev/circuit2vult/). The public path was checked with fixture PDF uploads, OCR of C1 (100 nF) and R1 (10 kΩ), and matching Vult exports at −1° and +1°. Both tilted open-pin controls withheld the draft. The Studio includes the browser solver, value controls, a listening probe, model equations and generated Vult. POC 00 is available from **Reference tests**.

The VPS uses a separate loopback systemd service on port 3010. The verified production deployment uses revision `b605517`, the application revision packaged in v0.3.1. New recognition changes require a deployment and a repeat of the public PDF check. The origin hostname currently also accepts public requests. Routing it exclusively through the Worker would require an Access policy and service credentials.

## Verified coverage

| Input | Result |
| --- | --- |
| Vector RC, series RLC, ideal Sallen-Key and two-page ladder | Graph and model checks use native KiCad or netlist fixtures. Studio compares compiled Vult with browser impulse responses and ngspice. |
| Two intact RC scans at 144 DPI | Both drafts match all four pin assignments, values and reference Vult at baseline and at 85%, 70%, 55% and 40% contrast. |
| Lower resolution and rotation | Small-angle alignment and one-pixel wire offsets are handled during proposal generation. Some degraded scans still require manual OCR correction or a better source scan. See the benchmark below. |
| Open resistor pin | All eleven conditions withhold the draft. |
| Alternate RC values | The pixel-only test reads a 220 nF capacitor. Full automatic recovery of this alternate circuit is still pending. |

The 33-case raster benchmark now produces twelve verified drafts. The Python suite ran 58 tests. Chromium exercised the Studio import, review, compilation, audition and export workflows. The fixtures cover specific RC layouts. Performance on arbitrary scanned pages remains unmeasured.

## Degraded scan benchmark

The three fixtures cover low-pass, high-pass and a deliberate open resistor pin. Reports record OCR outcomes, expected and observed pin routes, alignment and Vult equality. The review checks every span again on export. Small-angle alignment rotates the preview for analysis and maps the evidence back to the uploaded page in Studio. At low resolution, additional sharpening and a straight-span check handle narrow leads and one-pixel transverse offsets. Each proposed connection still requires ink along the complete span.


| Benchmark group | Matching pin candidate sets before → after | Correct OCR fields before → after |
| --- | --- | --- |
| 72 DPI, including reduced contrast | 7 → 11 of 24 | 0 → 0 of 24 |
| 96 DPI, including reduced contrast | 22 → 24 of 24 | 4 → 4 of 24 |
| ±1° rotation | 9 → 22 of 24 | 17 → 22 of 24 |

The original ten drafts still match the reference Vult. The high-pass scan at both tested angles now adds two matching drafts. The open resistor pin blocks drafts in all eleven conditions. A pin observation measures the candidate net set, including an empty set for the deliberately disconnected pin. Full 72 DPI and 96 DPI drafts remain pending.

### OCR in v0.3.1

The 96 DPI OCR follow-up increases correct fields from **4 to 10 of 24** across both contrast conditions and the three fixtures, with one fewer incorrect reading. It preserves all 12 verified drafts and the 11 open-pin controls. Stronger sharpening is limited to scans with adequate contrast, alongside the existing 72 DPI recovery. Independent OCR thresholds did not recover reliable 72 DPI labels. Full automatic drafts at both resolutions remain open. The online Studio includes this change.

### Low-resolution OCR fallback

The existing proposal runs first. For an incomplete scan near 96 DPI, an extra pass sharpens only the label image and retries existing crops at two scales. A recovered label requires agreement at both scales. The Studio exposes the extra readings for inspection. These suggestions still require review. Pin routes use the original wire evidence and continue to gate export.

Zerox renders documents to images and sends them to a vision model for Markdown. Vision Parse provides PDF-to-Markdown extraction with vision models. The Pipe adds document chunks and structured extraction. The relevant design idea is a second visual reading of a bounded region. This implementation keeps the existing pixel coordinates for inspection and reads the crops locally. The three projects were reviewed as references. [Zerox](https://github.com/getomni-ai/zerox/tree/91bbb20c50de86067670aa13833afa1b8a73c22e) · [Vision Parse](https://github.com/iamarunbrahma/vision-parse/tree/d286105f3ff18f034686a122de99ab38191f32a1) · [The Pipe](https://github.com/emcf/thepipe/tree/2b66762faa052c860fb38c59566aea46c47757e9)

For a second local engine at 72 and 96 DPI, create a separate virtual environment for the optional RapidOCR dependencies and opt in when starting Studio:

```sh
python -m venv .venv-vision
. .venv-vision/bin/activate
python -m pip install -r requirements-vision.txt
CIRCUIT_RAPIDOCR=1 python app.py
```

Replace `python app.py` with `python scripts/check_degraded_scans.py /tmp/circuit-vision-scans.json` to run the same benchmark with RapidOCR. The pinned package brings its own recognition model. Studio asks it to read existing label crops on the CPU. The fallback requires two agreeing readings and a syntactically valid RC field. The document stays on the machine running Studio. [RapidOCR, Apache-2.0](https://github.com/RapidAI/RapidOCR) · [Pinned package](https://pypi.org/project/rapidocr-onnxruntime/1.4.4/)

On the same 33-case benchmark, the Tesseract-only retry raises 96 DPI field matches from 10 to 11. With the optional RapidOCR pass, the results are:

| Effective resolution | Correct before → after | Incorrect before → after |
| --- | --- | --- |
| 96 DPI | 10 → 17 of 24 | 4 → 4 of 24 |
| 72 DPI | 0 → 1 of 24 | 0 → 0 of 24 |

All 12 verified drafts and 11 open-pin controls are preserved. These counts measure controlled degradations of three fixtures. Neither resolution produced a complete automatic draft in this run. A physical scan with known values is the next independent check.


### Native-resolution label cross-check

With RapidOCR enabled, incomplete low-DPI proposals get a second reading from a render at the source image's effective DPI. The render is resampled to the original preview coordinates so the Studio can show the same evidence crops. Each crop is read at two scales and two character widths. Conflicting corroborated results leave the current suggestion in place. Around 96 DPI, a stronger matching pair can correct an earlier suggestion while retaining its original readings. At 72 DPI, the cross-check fills unresolved fields only. Wire tracing and draft generation finish before this pass.

The 33-case benchmark with RapidOCR enabled compares this pass with the previous OCR pipeline:

| Effective DPI | Correct before → after | Incorrect before → after | Unresolved after |
| --- | --- | --- | --- |
| 96 | 17 → 24 of 24 | 4 → 0 | 0 |
| 72 | 1 → 6 of 24 | 0 → 0 | 18 |

The same 12 drafts match the reference Vult, all 11 open-pin cases withhold a draft, and the pin candidate sets match the previous run. The 96 DPI total includes label reads from open-pin scans that still require review. The benchmark uses controlled degradations of three fixtures. Independent physical scans remain to be measured.

### Independent raster OCR reference

The Hidden Data Centre LPG/VCA is a separate field-reading benchmark. Its published image shows the KiCad feedback pair R5 (100 kΩ) and C2 (100 pF). The two components share the op-amp output and inverting-input nodes. The check reads four manually bounded fields at controlled reductions of the published raster. It does not infer wiring or export this active circuit. The repository also contains a 72 DPI raster PDF of a different LTspice drawing. [Published KiCad image](https://github.com/thehiddendatacentre/Single_Supply_Synth_Circuits/blob/bd3cfff1c277d348f0425132961e2a2fec6823a2/LPG_VCA/LPG_VCA.png) · [Native KiCad schematic](https://github.com/thehiddendatacentre/Single_Supply_Synth_Circuits/blob/bd3cfff1c277d348f0425132961e2a2fec6823a2/LPG_VCA/LPG_VCA/LPG_VCA.sch)

Download the pinned PNG from that source and run `python scripts/check_external_rc_fields.py /path/to/LPG_VCA.png`. The script checks its SHA-256 before running. Its baseline matches 4/4 fields at 144 DPI, 2/4 at 96 DPI and 1/4 at 72 DPI. The upstream file is fetched separately and is not bundled.

## Reviewed RC netlist

Select the symbol region and IN, OUT and ground anchors. Expand a reference or value under the proposal evidence and select **Inspect crop** to see the label enlarged. Inspect the component values and wire paths. Export requires confirmation and the server checks the reviewed paths against the scanned image.

## Falstad relaxation oscillator

Select **Falstad relaxation oscillator** under **Reference tests** in Studio. The reference overlays CircuitJS and compiled Vult traces, reports their frequency difference and links the Vult source and original CircuitJS circuit. [Falstad circuit data](fixtures/falstad/relaxation-oscillator.ctz) · [Vult model](web/references/falstad_oscillator.vult) · [Measurements](web/references/falstad-oscillator.json)

The circuit is a 5 V Schmitt trigger with a 100 kΩ / 10 kΩ positive-feedback divider. A 1 kΩ series resistor and the 99.5 kΩ active side of the potentiometer drive the 39 nF timing capacitor. The capacitor returns to the loaded midpoint of the 10 kΩ / 10 kΩ divider. The second op-amp buffers the timing node. The Vult model solves the charge and discharge of that loaded RC network in closed form and starts in steady state. Use `process(0.0)` for Audio Out and `process(1.0)` for Audio 2 with separate, synchronized instance states. Both outputs are in volts. Compile with `vultc -jscode -samplerate 48000 web/references/falstad_oscillator.vult`.

| Measurement | CircuitJS | Vult |
| --- | ---: | ---: |
| Frequency | 40.455 Hz | 40.587 Hz |
| Voltage range, Audio Out | −0.001 to 5.001 V | 0 to 5 V |
| Voltage range, Audio 2 | 0.215 to 4.785 V | 0.216 to 4.784 V |

The frequency difference is 0.33%. The phase-aligned RMS differences are 0.074 V on Audio Out and 0.008 V on Audio 2. CircuitJS was sampled through its timestep API at both audio output nodes, using the supplied circuit and its 15.625 µs maximum timestep. Both traces exclude startup and average cycles aligned at rising edges. The checked measurement file supports offline regression tests. For a fresh CircuitJS capture, run `node scripts/check_falstad_oscillator.cjs --capture` with Chromium and network access. Then run `node scripts/check_falstad_oscillator.cjs` to verify the checked report using the locked Vult compiler. [CircuitJS upstream](https://github.com/sharpie7/circuitjs1)

## Korg Monotron Delay

POC 00 is one entry in the Studio reference tests.

The instrument is a behavioral player. The electrical audit covers the R71/C21/R73 branch and its open-wire control. Prepare the official PDF with the command below. Full schematic recovery and electrical validation of the complete instrument remain open.

## Hosting

The Studio page can run from a static host for the built-in examples and text netlists. Full PDF recognition, local OCR, confirmed scan review and Vult generation use the Python service. To publish the complete workflow, run that service on an application host and serve both the UI and API from the same origin. A Cloudflare Tunnel can route a public hostname to that service. GitHub Pages can host the static examples.

## Plans

1. Validate OCR on a physical 96 DPI scan of a known RC circuit and compare values and connections with its source schematic. Use the existing three-fixture benchmark to catch regressions in correct drafts, field readings and open-pin rejection. Continue with 72 DPI once the 96 DPI case is measured.
2. Validate small rotations and handwritten corrections on additional layouts and independent component values.
3. Extend verified graphs to multi-sheet designs and bounded Pultec and LA-2A stages with reference measurements.
4. Verify clean offline installation, review, export and audition before the 1.0 release.

The original experiments, source provenance and detailed measurements are preserved in the [0.1.0 engineering record](https://github.com/mdmarinato/circuit-to-vult/blob/v0.1.0/PROJECT.md).

## Verify and rebuild

Install Tesseract, Chromium and the ngspice shared library (`libngspice0` on Debian 13). In the project's virtual environment, run:

```sh
python -m pip install -r requirements-review.txt
npm ci
python scripts/prepare_reference.py
python -m unittest discover -s tests -v
python scripts/check_examples.py
python scripts/check_studio.py
python scripts/check_degraded_scans.py /tmp/circuit-degraded-scans.json
python scripts/build_lab.py --compiler node_modules/.bin/vultc
```

The Circuit2DSP check requires Playwright for Node, Chromium and the ngspice shared library. Playwright is pinned in package-lock.json. Chromium defaults to `/usr/bin/chromium` and can be set with `CHROMIUM_PATH`. It compares 48 kHz impulse responses from the browser solver and compiled Vult, and checks gain and phase against ngspice for the loaded RC ladder, the two second-order examples, and the isolated Korg branch. See the [48 kHz verification record](https://github.com/mdmarinato/circuit-to-vult/blob/v0.1.0/PROJECT.md#circuit2dsp-verification-at-48-khz).

The lab build regenerates the tracked `monotron.html` using the locked Vult compiler. It links to the official reference PDF and embeds the exact compiler input and generated JavaScript. Playback requires only the HTML and a browser.

### Experimental CLI validation

The staged CLI writes `vultgen/validation_report.json` under the output directory. A SPICE trace alone leaves the block `unverified`. The generic runner still needs a Vult testbench with matching stimuli and outputs. It exits with a nonzero status when a block lacks measurements, a comparison fails or no eligible blocks run. Only measured comparisons count toward the report totals. Use `scripts/check_studio.py` for the supported Studio models.

## Project map

| Path | Purpose |
| --- | --- |
| `app.py`, `converter.py`, `circuit_graph.py` | HTTP routes, PDF ingestion, shared netlist graph and RC code export |
| `vector_rc.py`, `rc_ladder.py`, `second_order.py` | Vector RC recognition, wire tracing, and fixed two-stage RC, RLC, and Sallen-Key export |
| `vector_kicad.py` | Default-color KiCad RLC and ideal Sallen-Key recognition and pin provenance |
| `web/circuit-studio.html`, `web/workbench.html` | Browser simulation and Vult export interfaces |
| `monotron_audit.py`, `fixtures/monotron/` | Scoped Korg pin audit, reference annotation and schematic crop |
| `circuit2vult/` | General reference extraction, block classification and Vult generation |
| `examples/`, `fixtures/` | End-user samples and ground-truth inputs for verification |
| `scripts/`, `tests/` | Reproducible lab build, regression tests and browser verification |

## Dependency licenses

Original circuit2vult code uses the [MIT License](LICENSE). Before packaging, retain version-specific dependency notices and verify redistribution rights for Korg schematics, their reproductions and external fixtures.

| Project | Use here | License |
| --- | --- | --- |
| Vult, by Leonardo Laguna Ruiz | Locked compiler used for the RC kernels and standalone instrument | MIT. See the license supplied with [the pinned npm package](https://www.npmjs.com/package/vult/v/0.4.15). |
| pdfplumber | PDF text and vector geometry in the Python service | MIT. [Upstream license](https://github.com/jsvine/pdfplumber/blob/stable/LICENSE.txt). |
| NumPy | Numerical routines in the reference extraction and DSP pipeline | BSD-3-Clause for NumPy, with bundled notices for its binary distribution. [Upstream license](https://numpy.org/doc/stable/license.html). |
| PDF.js | PDF text extraction when Studio is opened as a standalone file | Apache-2.0. [Upstream license](https://github.com/mozilla/pdf.js/blob/master/LICENSE). |
| Playwright and Chromium | Browser verification | Playwright is Apache-2.0. Chromium uses a BSD-style license and includes third-party notices. [Playwright license](https://github.com/microsoft/playwright/blob/main/LICENSE) · [Chromium license](https://chromium.googlesource.com/chromium/src/+/main/LICENSE). |
| ngspice | Independent analog response check | BSD-style terms for the core, with notices for contributed components. [Upstream licensing](https://ngspice.sourceforge.io/license.html). |

For distribution, review the license and notice files for the exact installed versions and their transitive dependencies. The Python requirements and npm lockfile identify the direct dependencies used by this repository.

### Deploy under the freeforge domain

Serve Circuit2DSP at `/circuit2vult/`. The application recognizes this prefix for the Studio, Workbench, examples and all upload endpoints. Use a checkout of the tested revision on the Oracle VM, with Node.js and Tesseract installed.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-review.txt
npm ci --omit=dev
.venv/bin/python app.py --port 3010
```

On the Oracle Linux 9 x86-64 deployment, Python 3.12 and Git came from BaseOS and AppStream, Node.js from the `nodejs:22/common` module, and Tesseract with `tesseract-langpack-eng` from Oracle Developer EPEL. Check `tesseract --list-langs` for `eng` and install the pinned dependencies in the virtual environment. The 1 GiB VM ran out of memory during package installation. A 2 GiB swap file and separate package transactions allowed setup to finish.

For an application-only update on this VM, fetch the verified Git tag, record the current revision, check out the tag, and restart `circuit2vult.service`. Check the loopback endpoint before testing the public link. The service can take a few seconds to start. Restore the preceding revision and restart if the new revision fails. The VPS checkout uses the public GitHub repository. An API token is needed for a Wrangler deployment when Worker code or configuration changes.

Run that final command under a separate systemd service using a dedicated unprivileged account and the checkout as its working directory. Keep the listener on loopback. In Cloudflare Tunnel, add a tunnel origin hostname pointing to `http://127.0.0.1:3010`. Restrict the origin hostname to the Worker using Cloudflare Access and a service token, supplied to the Worker as secrets.

In the existing freeforge Worker, forward just `/circuit2vult` and `/circuit2vult/*` before the asset fallback. Add both patterns to `assets.run_worker_first`, retaining `/oracle-health`. Redirect `/circuit2vult` to `/circuit2vult/` on the public host. For requests under `/circuit2vult/`, forward the original method, body, query and path to the fixed tunnel origin. Set the two Access headers from Worker secrets and use manual redirect handling. The Circuit2DSP README can carry the public link after verification.

Verify the existing freeforge homepage and health response alongside a vector upload and raster OCR review at the public path. The same path can be tested locally with `CIRCUIT_PREFIX=1 python scripts/check_studio.py`.
