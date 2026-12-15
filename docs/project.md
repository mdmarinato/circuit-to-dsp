# Circuit2DSP project record

## Current release

[Circuit2DSP 0.3.2](../RELEASE.md) brings circuit selection, playback, measurement and export into one Studio workspace. See the [Studio guide](studio.md) for a comparison walkthrough and the [degraded scan benchmark](#degraded-scan-benchmark) for recognition results.

## Deployment history

The live Circuit2DSP Studio runs on the Oracle VPS behind a Cloudflare Tunnel. The Freeforge Worker routes Studio and API requests to the tunnel. The current public address and the legacy Freeforge path both responded after deployment. [Live Studio](https://circuit2dsp.mdmarinato.dpdns.org/) · [Freeforge Worker](https://github.com/mdmarinato/freeforge) · [Legacy address](https://freeforge.mdmarinato.workers.dev/circuit2vult/)

On December 14, 2026, the VPS moved from `ee3a549` to `bf77678`. The public Studio assets matched the revision and a two-run JSON export passed.

On December 9, 2026, production moved from `ae0e178` to `92333d8` from `codex/circuit2dsp-foundation`. The VPS runs `circuit2vult.service` on loopback port 3010. After deployment, the public API returned the Studio catalog, recognized and exported the intact high-pass RC scan as Vult, and withheld the draft for the open-wire scan. Use the [deployment procedure](#deploy-under-the-freeforge-domain) for future application updates and repeat those public checks. [Deployed commit](https://github.com/mdmarinato/circuit2dsp/commit/92333d8fa1d8185799a5e031b3ef15a95daaf6db) · [Revision checks](https://github.com/mdmarinato/circuit2dsp/actions/runs/48396116176)

The origin hostname also accepts public requests. Routing it exclusively through the Worker requires an Access policy and service credentials.

## Verified coverage

All 11 library entries share the Studio workspace. Nine editable models have nominal ngspice references. The oscillator uses CircuitJS traces and the Wave Animator has its own pin and audio checks. See [controls and export](studio.md#adjust-a-circuit) for the two-terminal potentiometer model.

| Input | Result |
| --- | --- |
| Vector RC, series RLC, ideal Sallen-Key and two-page ladder | Graph and model checks use native KiCad or netlist fixtures. Studio compares compiled Vult with browser impulse responses and ngspice. |
| Series RLC text netlists | OUT across the grounded capacitor, resistor, or inductor yields low-pass, band-pass, or high-pass Vult. The other two elements can exchange positions in the series path. |
| Two intact RC scans at 144 DPI | Both drafts match all four pin assignments, values and reference Vult at baseline and at 85%, 70%, 55% and 40% contrast. |
| Lower resolution and rotation | Small-angle alignment and one-pixel wire offsets are handled during proposal generation. Some degraded scans still require manual OCR correction or a better source scan. See the benchmark below. |
| Open resistor pin | All eleven conditions withhold the draft. |
| Alternate RC values | The 144 DPI rotated-label fixture recovers 22 kΩ and 220 nF from pixels and exports the reference Vult after confirmation. |

The production revision passed 67 Python tests and the Chromium checks for Studio import, review, compilation, audition and export. The fixtures cover specific RC layouts. Performance on arbitrary scanned pages remains unmeasured.

### Series RLC output models

The exporter verifies one resistor, one inductor, and one capacitor on a single path from IN through OUT to ground. It computes the transfer function as the impedance from OUT to ground divided by the total series impedance and applies the bilinear transform at 48 kHz. Series RLC band-pass and high-pass are available in the Studio picker and as text netlists. [Band-pass netlist](../examples/series_rlc_band_pass.cir) · [High-pass netlist](../examples/series_rlc_high_pass.cir)

The Studio verification compares the compiled Vult impulse with its browser solver and compares gain and phase with ngspice at five bilinear-mapped frequencies from 125 Hz to 12 kHz. The tests cover 300 Ω, 100 nF, and both 100 mH and 200 mH. They also check DC gain, audition, and download through Workbench.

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

Download the pinned PNG from that source and run `python scripts/check_external_rc_fields.py /path/to/LPG_VCA.png`. The script checks its SHA-256 before running. On Tesseract 5.5.0, baseline OCR matches 4/4 fields at 144 DPI, 2/4 at 96 DPI and 1/4 at 72 DPI. A second reading directly from the low-resolution raster raises the combined coverage to 4/4 at 96 DPI by recovering both references and to 2/4 at 72 DPI by recovering `100pF`. The report shows the baseline and source readings for each crop. The upstream file is fetched separately and is not bundled.

### Independent-layout recognition baseline

Run `make recognition-report` to generate `build/independent-scans.json`. The suite digitizes KiCad and authored RC layouts with alternate values, rotated labels, a detour, a sideways capacitor, an open connection and a crossing conflict. It uses operator-provided anchors at 144, 96 and 72 DPI. With Tesseract 5.5.0 alone, **2/12 intact cases exported using OCR labels**. Among the 48 label fields of intact cases, 11 were correct, 1 incorrect and 36 unresolved. The two cases use the KiCad fixture at 144 and 96 DPI. With optional RapidOCR, **3/12 exported using OCR labels**. Low-DPI runs include correlated variants of the same layouts. Scans from physical devices remain a separate measurement.

With reference labels supplied to simulate manual entry, **12/12 intact cases exported** with Vult identical to the vector reference. This pass uses the proposed wire paths and rechecks them through the reviewed exporter. The report records the anchor coordinates and both export outcomes for each case. Ground anchors now sit on the wire, just inside the drawn endpoint, across the authored layouts and negative controls. Both export paths blocked **6/6 negative controls** in both OCR configurations. The crossed layout reports an OUT-to-ground conflict even when the four individual pin routes are available.

| Source DPI | Exact export with OCR labels (Tesseract) | Exact export with OCR labels (Tesseract and RapidOCR) | Exact export with reference labels |
| --- | ---: | ---: | ---: |
| 144 | 1/4 | 2/4 | 4/4 |
| 96 | 1/4 | 1/4 | 4/4 |
| 72 | 0/4 | 0/4 | 4/4 |

The report's `by_dpi` section records those denominators and field outcomes at each resolution. All 16 Tesseract fields at 72 DPI were unresolved in this suite. The low-resolution review can build a draft when later OCR passes complete the fields and every pin has one proposed route. The draft still requires confirmation and the same wire checks on export.

#### Additional low-resolution layouts

The report's `held_out` section keeps a separate denominator for two new drawings and an open-ground control. It varies resolution, contrast, and tilt. The 96 DPI scans use 80% contrast. The 72 DPI scans use 65% contrast and a 0.7° tilt. The layouts exercise quarter-turn resistor labels, a compact high-pass layout, and decimal values. Each case records incorrect numeric tokens and suffixes separately from unresolved readings.

With Tesseract 5.5.0, the previous reviewer produced 0/4 exact exports from OCR labels. The wider label search and quarter-turn pass recover both 96 DPI exports. The 72 DPI cases require typed labels before confirmation. Reviewed exports match the reference for all four intact cases. Both open-ground cases stay blocked, along with the six controls in the original benchmark. The quarter-turn pass requires a reference and a value from different crops in one orientation.

#### Labels below or to the left of a symbol

When the first label search is incomplete and all pin routes are unique, the reviewer also looks below components with horizontal pins and to the left of components with vertical pins. It accepts a reference and value together when two readings agree and both words fit within the crop. At reduced resolution, the second reading uses a rendering at the source resolution. A lone value in an incomplete proposal also needs corroboration on the source grid. In the independent benchmark this left the earlier `7m` misreading of `220n` unresolved while keeping both exact Tesseract exports.

A separately drawn RC regression places the resistor labels below its body and the capacitor labels to its left. At 72 and 96 DPI, the earlier reviewer did not produce a draft. The new pass proposes `R8 68k` and `C4 47n` at both resolutions and the reviewed Vult equals the reference netlist's output. Opening the ground wire blocks the draft at both resolutions. This test uses one layout at two resolutions, with operator-provided anchors.

#### Direct source crops for small labels

For a low-resolution proposal with one route per pin, the final OCR pass can map an unresolved label box back to the source raster and enlarge it in one step. It accepts a complete field when two scale readings agree and preserves the preview coordinates used by the evidence panel. The independent-layout benchmark still exports 2/12 with Tesseract alone and 12/12 with reference labels. Both paths block all six negative controls.

A smaller-label variant of the drawn RC fixture at 96 DPI recovers `R3` through this pass. The earlier reviewer left that reference unresolved. The confirmed draft exports the Vult generated from the reference netlist with `R3 39k` and `C6 56n`. At 72 DPI this variant still has unresolved labels.

#### Locating shifted labels by their ink

When a low-resolution proposal has one route per pin and labels still need review, the reviewer searches wider regions above or to the right of each symbol. It groups dark pixels into horizontal word crops, keeps the crop coordinates as evidence, and reuses the two-scale source reader. A small baseline mark between taller strokes can indicate a decimal point. In that case an OCR reading with a missing decimal point is withheld for review.

In the shifted-label regression, the reviewer now produces an exact reviewed export for `R7 125k` and `C3 47n` at 72 DPI and for `R7 12.5k` and `C3 4.7n` at 96 DPI. Earlier OCR left at least one reference unresolved in each case. At 72 DPI the decimal variant remains incomplete. The reviewer withholds `125k` and `47n` for the labels that contain decimal points. The regression uses one drawn layout with different label values and operator-provided anchors.

#### Automatic labels at 96 DPI and reviewed export at 72 DPI

The rotated-label KiCad example now proposes all four labels at 96 DPI. Once every pin has a unique route, the fallback tests the two vertical resistor fields in separate crops. It uses a contrast-normalized resistor reference and a nearest-neighbor view of the source raster for the resistor value and capacitor reference. Each recovered field must agree across two scales. Chromium confirmed that the reviewer only needed to confirm the proposed labels and routes, after which the exported Vult matched the vector reference.

At 72 DPI, the same reference exports after the reviewer enters unreadable labels. A nearest-neighbor view locates the symbols, and the exporter checks each span against the original preview with the low-resolution ink cutoff. The same layout with an opened wire stays blocked at both resolutions. The automatic benchmark counts only proposals with no typed corrections.

#### Orthogonal wire detours

The raster reviewer can follow multiple right-angle turns when direct routing leaves a pin unresolved. It can start on a shorter lead when a bend occurs before the nominal pin position. The trace uses separate horizontal and vertical runs, excludes component bodies, and forbids turns at a four-arm crossing. The exporter verifies every span against the scan, including the initial lead. Tests cover an unmarked crossing and an open gap on the detour itself.

For the independent suite's `ground-detour` fixture, the bent wire is on the capacitor's OUT side. The ground anchor is placed inside the painted endpoint. All four pin routes match at 144, 96, and 72 DPI. Before counting detected symbols, the reviewer applies the same body proportions used for pin validation. This rejects the extra capacitor candidate formed by two legs of the detour at 96 DPI. The change brings the Tesseract-only benchmark from 6/12 to 7/12 intact cases with all four routes matched. The reviewed Vult matches the vector reference at all three detour resolutions, and cutting a leg blocks export at each resolution.

At 144 DPI, the optional RapidOCR configuration (`CIRCUIT_RAPIDOCR=1`) corroborates both missing references at two scales. With Tesseract alone, the reviewer can enter those references manually. At 96 DPI, Chromium verified that entering the four missing labels and confirming the routes exports the exact Vult reference at a 320-pixel viewport. The 18-case independent benchmark has 2/12 correct exports with Tesseract and 3/12 with RapidOCR. Both configurations block all six negative controls.

## Reviewed RC netlist

For scanned PDFs, PNG, JPEG or still GIF images, select the symbol region, then place the IN, OUT and ground anchors on their wires. When visible ink joins anchors for different nets outside the detected symbol bodies, Studio shows a conflict and withholds the export controls. Check the anchor placement and inspect the crossing. Expand a reference or value under the proposal evidence and select **Inspect crop** to see the label enlarged. Inspect the component values and wire paths. Export requires confirmation and the server checks the reviewed paths against the scanned image.

## Falstad relaxation oscillator

Select **Relaxation oscillator** in **Circuit library** in Studio. The reference overlays CircuitJS and compiled Vult traces, reports their frequency difference and links the Vult source and original CircuitJS circuit. [Falstad circuit data](../fixtures/falstad/relaxation-oscillator.ctz) · [Vult model](../web/references/falstad_oscillator.vult) · [Measurements](../web/references/falstad-oscillator.json)

The circuit is a 5 V Schmitt trigger with a 100 kΩ / 10 kΩ positive-feedback divider. A 1 kΩ series resistor and the 99.5 kΩ active side of the potentiometer drive the 39 nF timing capacitor. The capacitor returns to the loaded midpoint of the 10 kΩ / 10 kΩ divider. The second op-amp buffers the timing node. The Vult model solves the charge and discharge of that loaded RC network in closed form and starts in steady state. Use `process(0.0)` for Audio Out and `process(1.0)` for Audio 2 with separate, synchronized instance states. Both outputs are in volts. Compile with `vultc -jscode -samplerate 48000 web/references/falstad_oscillator.vult`.

| Measurement | CircuitJS | Vult |
| --- | ---: | ---: |
| Frequency | 40.455 Hz | 40.587 Hz |
| Voltage range, Audio Out | −0.001 to 5.001 V | 0 to 5 V |
| Voltage range, Audio 2 | 0.215 to 4.785 V | 0.216 to 4.784 V |

The frequency difference is 0.33%. The phase-aligned RMS differences are 0.074 V on Audio Out and 0.008 V on Audio 2. CircuitJS was sampled through its timestep API at both audio output nodes, using the supplied circuit and its 15.625 µs maximum timestep. Both traces exclude startup and average cycles aligned at rising edges. The checked measurement file supports offline regression tests. For a fresh CircuitJS capture, run `node scripts/check_falstad_oscillator.cjs --capture` with Chromium and network access. Then run `node scripts/check_falstad_oscillator.cjs` to verify the checked report using the locked Vult compiler. [CircuitJS upstream](https://github.com/sharpie7/circuitjs1)

## Korg Monotron Delay

Open **Monotron Delay** in the library, then choose **Inspect source branch** for the audit and the POC 00 player.

The instrument is a behavioral player. The electrical audit covers the R71/C21/R73 branch and its open-wire control. Prepare the official PDF with the command below. Full schematic recovery and electrical validation of the complete instrument remain open.

## Circuit record and audio comparison

The BMC011 view renders the existing catalog record as three independent evidence axes and downloads a JSON projection. The record includes the original schematic revision and fingerprint, hashes for the returned netlist and Vult, and the same stimulus shown next to the generated audio. Scan import hashes the matched netlist returned by the service.

The [Studio comparison tools](studio.md) use active circuit settings or selected captures. The hardware mode requires a local WAV and manual alignment. [Physical capture and assistive testing](physical-validation.md)

## Hosting

The Studio page can run from a static host for the built-in examples and text netlists. Full PDF recognition, local OCR, confirmed scan review and Vult generation use the Python service. To publish the complete workflow, run that service on an application host and serve both the UI and API from the same origin. A Cloudflare Tunnel can route a public hostname to that service. GitHub Pages can host the static examples.

## Verify and rebuild

Install Tesseract, Chromium and the ngspice shared library (`libngspice0` on Debian 13). In the project's virtual environment, run:

```sh
python -m pip install -r requirements-review.txt
npm ci
make verify
```

The Circuit2DSP check requires Playwright for Node, Chromium and the ngspice shared library. Playwright is pinned in package-lock.json. Chromium defaults to `/usr/bin/chromium` and can be set with `CHROMIUM_PATH`. It compares 48 kHz impulse responses from the browser solver and compiled Vult, and checks gain and phase against ngspice for the loaded RC ladder, the three series RLC outputs, the ideal Sallen-Key model, and the isolated Korg branch. See the [48 kHz verification record](https://github.com/mdmarinato/circuit2dsp/blob/v0.1.0/PROJECT.md#circuit2dsp-verification-at-48-khz).

Run `make fidelity-report` for electrical measurements only. The default output is `build/rc-fidelity.json`. It measures 10 kΩ and 100 nF RC low-pass and high-pass filters at 48 kHz. It includes analytical responses, compiled Vult, and ngspice at nominal and bilinear-mapped frequencies. A 1% resistance mutation verifies that the comparison detects an implementation change. [Studio upload audit](audit/studio-upload.md)

The CI runs the same `make verify` command. It checks the tracked lab in memory and writes the scan report to `build/degraded-scans.json` by default. Set `SCAN_REPORT` to use a different path.

To intentionally regenerate the lab, run `python scripts/build_lab.py --compiler node_modules/.bin/vultc`. The lab build regenerates the tracked `monotron.html` using the locked Vult compiler. It links to the official reference PDF and embeds the exact compiler input and generated JavaScript. Playback requires only the HTML and a browser.

### Experimental CLI validation

The staged CLI writes `vultgen/validation_report.json` under the output directory. A SPICE trace alone leaves the block `unverified`. The generic runner still needs a Vult testbench with matching stimuli and outputs. It exits with a nonzero status when a block lacks measurements, a comparison fails or no eligible blocks run. Only measured comparisons count toward the report totals. Use `scripts/check_studio.py` for the supported Studio models.

## Project map

| Path | Purpose |
| --- | --- |
| `app.py`, `converter.py`, `circuit_graph.py` | HTTP routes, PDF ingestion, shared netlist graph and RC code export |
| `vector_rc.py`, `rc_ladder.py`, `second_order.py` | Vector RC recognition, wire tracing, and two-stage RC export with an optional variable resistor, RLC and Sallen-Key export |
| `vector_kicad.py` | Default-color KiCad RLC and ideal Sallen-Key recognition and pin provenance |
| `web/circuit-studio.html`, `web/studio.css`, `web/audit.js` | Browser solver, Studio layout and session test log |
| `monotron_audit.py`, `fixtures/monotron/` | Scoped Korg pin audit, reference annotation and schematic crop |
| `circuit2vult/` | General reference extraction, block classification and Vult generation |
| `examples/`, `fixtures/` | End-user samples and ground-truth inputs for verification |
| `scripts/`, `tests/` | Reproducible lab build, regression tests and browser verification |

## Engineering baseline

| Stage | Current implementation | Coverage and limits |
| --- | --- | --- |
| Intake, extraction, and review | `app.py` and `converter.py` connect upload and analysis. `vector_rc.py`, `vector_kicad.py`, `scan_terminals.py`, and `scripts/review_raster_rc.py` interpret geometry, pins, and text in supported workflows. | Tests cover crossings, junctions, rotation, open pins, OCR, and KiCad export variants. Low-resolution and independent layouts exercise alternate values and sources. |
| Circuit graph and generation | `circuit_graph.py` reads and serializes the graph. `rc_ladder.py`, `second_order.py`, and `parallel_rc.py` implement bounded families. Experimental `circuit2vult/` extracts parts and nets, classifies blocks, and includes SPICE, MNA, templates, and validation. | Netlists, PDFs, and reviewed graphs have regression cases. General block-level MNA integration is partial. Pultec and LA-2A stages need specific topologies and references. |
| Verification and repeatability | `scripts/spice_decks.py` builds reference decks. The Studio tests compare gain, phase, and impulse responses. BMC011 and Falstad have dedicated trials. | The tests cover documented cases and stimuli. Shared electrical reporting beyond RC and paired hardware comparisons remain open. `make verify` serves local and CI runs. |
| Catalog and listening | `database/circuits/<id>/record.json` stores provenance and verification. `circuit_catalog.py` supplies the Studio list. `web/circuit-studio.html` and `web/workbench.html` provide playback and review. | BMC011 is the current end-to-end module. The catalog separates verification axes and supports generated stimuli when reference audio is unavailable. |

### Monotron scope

| Block or path | Source |
| --- | --- |
| VCO and LFO | Generation and modulation templates in `circuit2vult/vultgen/templates.py`. |
| VCF and amplification | Behavioral filter and amplifier templates with model-specific parameters. |
| Delay and power | PT2399 behavioral template and bias reference. |
| Routing and controls | Instrument template and `web/player-entry.vult`. SHA-256 selects the reference PDF for the experimental pipeline. |
| R71/C21/R73 | Independent electrical audit in `monotron_audit.py`. Graph and netlist paths emit identical Vult for the intact branch. The open-wire control blocks netlist export. Studio compares the isolated branch against ngspice. |

See the [integrated Studio direction](roadmap.md#integrated-studio-direction) for planned work on upload, measurements, recognition, and the circuit record.

## Dependency licenses

Original circuit2vult code uses the [MIT License](../LICENSE). Before packaging, retain version-specific dependency notices and verify redistribution rights for Korg schematics, their reproductions and external fixtures.

| Project | Use here | License |
| --- | --- | --- |
| Vult, by Leonardo Laguna Ruiz | Locked compiler used for the RC kernels and standalone instrument | MIT. See the license supplied with [the pinned npm package](https://www.npmjs.com/package/vult/v/0.4.15). |
| pdfplumber | PDF text and vector geometry in the Python service | MIT. [Upstream license](https://github.com/jsvine/pdfplumber/blob/stable/LICENSE.txt). |
| NumPy | Numerical routines in the reference extraction and DSP pipeline | BSD-3-Clause for NumPy, with bundled notices for its binary distribution. [Upstream license](https://numpy.org/doc/stable/license.html). |
| PDF.js | PDF text extraction when Studio is opened as a standalone file | Apache-2.0. [Upstream license](https://github.com/mozilla/pdf.js/blob/master/LICENSE). |
| axe-core | Automated accessibility checks | MPL-2.0. [License](https://github.com/dequelabs/axe-core/blob/v4.10.3/LICENSE). |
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

For an application-only update, run [the deploy script](../scripts/deploy-vps.sh) as the account that owns the service checkout and can restart `circuit2vult.service` through sudo. Pass the full commit SHA and its Git ref. The script reads the checkout path from the unit, verifies the commit against the fetched ref, restarts the service and checks the loopback Studio API. It exports an intact RC scan and checks that an open-wire scan withholds an OCR draft. If the update fails, it restores the previous checkout and restarts the service. The installed Python, Node and Tesseract dependencies are required.

```sh
bash scripts/deploy-vps.sh "$revision" "$ref"
```

Run the application server (`app.py --port 3010`) under a separate systemd service using a dedicated unprivileged account and the checkout as its working directory. Keep the listener on loopback. In Cloudflare Tunnel, add a tunnel origin hostname pointing to `http://127.0.0.1:3010`. Restrict the origin hostname to the Worker using Cloudflare Access and a service token, supplied to the Worker as secrets.

In the existing freeforge Worker, forward just `/circuit2vult` and `/circuit2vult/*` before the asset fallback. Add both patterns to `assets.run_worker_first`, retaining `/oracle-health`. Redirect `/circuit2vult` to `/circuit2vult/` on the public host. For requests under `/circuit2vult/`, forward the original method, body, query and path to the fixed tunnel origin. Set the two Access headers from Worker secrets and use manual redirect handling. The Circuit2DSP README can carry the public link after verification.

Verify the existing freeforge homepage and health response alongside a vector upload and raster OCR review at the public path. The same path can be tested locally with `CIRCUIT_PREFIX=1 python scripts/check_studio.py`.
