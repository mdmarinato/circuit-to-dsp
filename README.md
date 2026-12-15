# Circuit2DSP

Inspect schematics, audition circuits and export Vult DSP. Start with a built-in filter or upload a schematic to inspect its connections and hear how component values affect the output.

[Open Circuit2DSP](https://circuit2dsp.mdmarinato.dpdns.org/) · [Download the latest release](https://github.com/mdmarinato/circuit2dsp/releases/latest) · [Project status](#verified-coverage)

**Version 0.3.2** by **mdmarinato** · [Release notes](#release-032) · [Studio guide](#studio-measurements-and-validation) · [Contents](#contents)

The hosted Studio is deployed separately. Open **Circuit library** to check the running version.

## Contents

[Quick start](#quick-start) · [Install](#run-locally) · [Release 0.3.2](#release-032) · [Studio controls](#studio-measurements-and-validation) · [Supported models](#verified-coverage) · [Tests](#verify-and-rebuild) · [Security and privacy](#security-and-privacy) · [Contributing](#contributing-to-circuit2dsp) · [License](#attribution-and-use) · [VPS](#deploy-under-the-freeforge-domain)

## Quick start

1. Open **Circuit library**. Choose a category or search by name or designer. All 11 circuits open in the same workspace.
2. Choose **RC ladder with potentiometer** and press **Listen**. Adjust VR1, change the output capacitor or switch the load. Click a node to move the listening probe.
3. Open **Inspector → Validation**. Check which measurements apply to the current settings, then choose **Export Vult**.

To use your own drawing, choose **Convert circuit**. A successful conversion opens **Vult source**. If a scan needs corrections, use [manual review](#reviewed-rc-netlist). The BMC011 reference also offers SPICE and a generated WAV.

| Supported input | Try it |
| --- | --- |
| Vector schematics | [RC](examples/vector_rc.pdf) · [Series RLC](fixtures/kicad/series_rlc.pdf) · [Sallen-Key](fixtures/kicad/sallen_key.pdf) |
| Netlist text (`.txt`, `.netlist`, `.cir`, `.net`, `.sp`, `.spice`), Markdown and PDFs with selectable netlist text | [Text netlist](examples/loaded_rc.cir) · [PDF netlist](examples/loaded_rc_multipage.pdf) |
| Reviewed RC scans in PDF, PNG, JPG/JPEG or still GIF | [Low-pass](fixtures/raster/low_pass_scan.pdf) · [High-pass](fixtures/raster/high_pass_scan.pdf) |
| Audited BMC011 PDF and compatible color scans | [Wave Animator manual](https://www.bartonmusicalcircuits.com/saw/documentation.pdf) · [Module guide and validation](#bmc011-wave-animator) |

Files can be up to 10 MB. PDFs are limited to 20 pages and standalone images to 20 megapixels. Markdown can contain one fenced `spice` or `netlist` block, or one `.netlist … .end` block. Convert a board photo using its matching schematic or a verified netlist. Low-resolution schematics may need a clearer source or manual review. [Tested scan conditions](#degraded-scan-benchmark) · [Optional local OCR fallback](#low-resolution-ocr-fallback)

## Audit a circuit

1. Select **RC low-pass**, choose **sine** and listen at **OUT**. Check the original parts in **Inspector → Components**.
2. Choose **Validation → Run validation** and **Capture run**. Inspect gain, phase and the −3 dB crossing in **Measurements**.
3. Change R1. In **Compare**, select **Original vs modified**, choose **Prepare audio** and switch between **Listen A**, **Listen B** and **Difference**.
4. Capture again. Compare the two rows in **Test history** or download the full session with **Export report**. Reloading clears the history.

Nine circuits include ngspice measurements for 15 configurations. On either RC ladder, use [Signal path](#switch-the-signal-path) to change the output capacitor or disconnect the load. Other supported settings can still be checked against compiled Vult. Hardware comparisons require a paired recording and calibration. [Measurement methods, limits and exports](#studio-measurements-and-validation) · [Hardware protocol](#physical-and-assistive-validation-for-circuit2dsp)

## Run locally

Use Python 3.12 and Node.js 22 or newer. The reference setup is Debian 13 x86-64.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
npm ci --omit=dev
python app.py
```

Open **http://127.0.0.1:3000/**. For scan proposals, also install Tesseract and `requirements-review.txt`. Run `python scripts/prepare_reference.py` to retrieve the checksum-verified Monotron schematic for the pin audit. [Local checks and dependencies](#verify-and-rebuild)

## Release 0.3.2

<!-- release-start -->
By **mdmarinato**

### From schematic to sound

Open **Circuit library** and search for a circuit by name, category or designer. Select RC low-pass, start playback and move the probe to hear another node. Change a component value, compare the original and modified signals, then export the Vult source.

### Changes since 0.3.1

- Circuit2DSP now groups its conversion modules in `circuit2dsp/` and browser assets in `web/`. The service entry point stays at `app.py`.
- All 11 library entries open in the same workspace. Switch between the two oscillator outputs or play the Wave Animator without leaving Studio. The Inspector shows validation evidence for the selected model.
- Studio brings the circuit library, Inspector, audio comparison and test history into one workspace. Export a session report before reloading the page.
- The BMC011 Wave Animator and Falstad relaxation oscillator provide worked examples. Their models apply to those specific circuits.
- Editable parts share sliders, presets and reset buttons. The RC ladder with potentiometer exports an adjustable Vult model. Its nominal response includes five ngspice measurements.
- Both RC ladders include an output capacitor selector and a 22 kΩ load switch. The diagram, validation and exported code follow the connected parts.
- Keyboard and narrow-screen checks cover the library and signal controls.
- Scan review can recover more small, shifted and rotated labels. Inspect uncertain values and connections before exporting a reviewed circuit.
- The circuit library displays the Studio version and links to its release. Documentation links now point to the Circuit2DSP repository.

### Verification limits

Nine circuits include ngspice measurements for 15 configurations. A comparison with compiled Vult checks the software implementation. Hardware validation requires calibrated recordings from the physical circuit. An incomplete scan may still need manual review.

### Downloads

Download all three assets into one directory and run `sha256sum -c SHA256SUMS.txt` before extracting the archive.

- `circuit2dsp-0.3.2.tar.gz` contains the source, examples, tests and setup instructions.
- `poc-00.html` opens the standalone Monotron Delay behavioral player.
- `SHA256SUMS.txt` lists the hashes of both files.

The hosted Studio is deployed separately. Existing CLI paths and the legacy Freeforge route retain the name `circuit2vult`.

[Source and downloads](https://github.com/mdmarinato/circuit2dsp/releases/tag/v0.3.2) · [Verification workflow](https://github.com/mdmarinato/circuit2dsp/actions/workflows/release.yml)
<!-- release-end -->

## Security and privacy

- Use the local Python service for private schematics. The hosted service receives uploaded files for analysis. The server processes uploads in a temporary directory. Hosting providers may log request metadata. The hardware comparison WAV stays in the browser.
- Treat exported reports as sensitive. They can include netlists, component values, source code, file names and measurement notes. Remove private data before sharing.
- Report ordinary bugs through [GitHub Issues](https://github.com/mdmarinato/circuit2dsp/issues). For security concerns, request a private contact from **mdmarinato** without posting sensitive details, credentials or exploit steps. Include the affected version and impact privately.
- Test the latest release before reporting a defect. Verify downloaded checksums and run the service unprivileged on loopback behind an authenticated proxy where required.

## Repository layout

| Path | Contents |
| --- | --- |
| [`app.py`](app.py) and [`web/`](web) | Studio HTTP server and browser code |
| [`circuit2dsp/`](circuit2dsp) | Schematic intake, graphs, circuit models and audits |
| [`circuit2vult/`](circuit2vult) | Experimental staged schematic conversion CLI |
| [`database/`](database) | Schematic source catalog, audits and references |
| [`examples/`](examples) and [`fixtures/`](fixtures) | Sample inputs and regression cases |
| [`scripts/`](scripts) and [`tests/`](tests) | Build, audit and test tools |

[Contributing](#contributing-to-circuit2dsp) · [Project status and benchmarks](#verified-coverage) · [Rebuild and test](#verify-and-rebuild) · [Conversion and validation plan](#circuit2dsp-conversion-and-validation-roadmap)

## Attribution and use

The online Studio runs on the Oracle VPS used by **freeforge**. The freeforge Cloudflare Worker forwards Studio requests through a Cloudflare Tunnel to that VPS. [freeforge](https://github.com/mdmarinato/freeforge) · [VPS setup and troubleshooting](https://github.com/mdmarinato/freeforge/blob/main/guides/stack.md) · [Studio deployment record](#deployment-history)

Original Circuit2DSP code is distributed under the MIT license. The historical project name is circuit2vult. Credits and copyright notices remain with their respective authors. Vult, dependencies and reference schematics retain their own terms. [License](LICENSE) · [Vult by Leonardo Laguna Ruiz](https://www.vult-dsp.com/) · [Dependency licenses](#dependency-licenses)

## Studio measurements and validation

Choose a category in **Circuit library**, then select a circuit. All 11 entries use the same workspace. **Listen**, **Export Vult** and the Inspector follow the selection. Switching circuits stops the previous audio. Open **Validation** to check which evidence applies to the active circuit.

| Category | Circuits | What to check |
| --- | --- | --- |
| Effects | Monotron Delay | Probe the R71/C21 branch with R73 and the test load. **Inspect source branch** opens the pin audit. The optional full player models the effect separately. |
| Filters | RC low-pass, RC high-pass, loaded RC ladder, three series RLC outputs and Sallen-Key low-pass | Edit values, probe nodes and capture runs. **Run validation** compares OUT with compiled Vult and checks matching ngspice data. |
| Filters | RC ladder with potentiometer | Set VR1, listen, validate the response and export the selected position. |
| Oscillators | Relaxation oscillator | Switch between the Schmitt trigger and buffered output. Compare the stored CircuitJS and Vult traces, frequency and RMS error. The four-second preview repeats a Vult cycle with DC removed. |
| Wave shaping | BMC011 Wave Animator | Play the generated audio, read the pin audit, inspect the SPICE netlist and download the model or record. Hardware comparison is pending. |

**Convert circuit** imports a file. For editable circuits the listening probe controls playback and the measurement graph. Vult export and validation target OUT. Reference models expose their recorded evidence and source in the same Inspector. Live probe and component controls apply only to editable models.

### Adjust a circuit

Use a slider for continuous changes, the preset selector for repeatable values and **Reset** to restore a component. The Components tab compares original and current values. Each edit clears the previous validation. Capture a run before changing settings to compare it later.

**RC ladder with potentiometer** models a 22 kΩ potentiometer wired as a two-terminal variable resistor. Select 50% for 11 kΩ. **Run validation** compares the browser solver and compiled Vult at that position. Reset VR1 to 100% to restore the nominal ngspice comparison. The minimum is 1% (220 Ω) to avoid a zero-resistance branch.

In exported Vult, `process(x)` uses the selected position. Call `filter_sample(x, setting)` to vary the resistance while retaining capacitor state. The two-stage model supports one variable series or load resistor. The model does not simulate a three-terminal divider.

#### Switch the signal path

Both RC ladders have two ideal switches under **Signal path**. **Output capacitor** connects either C2 or C3 between OUT and ground. **Output load** connects or disconnects a 22 kΩ resistor across those nodes. Use the arrow keys on the selector and Space on the load button. The status line names the connected capacitor and load state.

Changing a contact rebuilds the active netlist, clears earlier measurements and preserves component adjustments. Inspect **Netlist** to see the connected parts. **Export Vult** uses that wiring. Choose another position and export again for a different topology. The model omits contact bounce and switching transients.

Each ladder has four nominal ngspice comparisons. The nine editable circuits and six extra switch configurations give 15 reference responses. Edited component values require a new comparison. A captured run includes the contact positions and active netlist.

### Measure

RMS, absolute peak and DC offset use the most recent 4,096 probe samples before monitor gain and soft clipping. The live rate follows the audio device when listening. The simulation runs independently when playback is off.

The response graph uses a separate, zero-state 48 kHz simulation. It evaluates an 8,192-sample impulse at 121 logarithmically spaced frequencies from 20 Hz to 20 kHz. The table reports gain and phase at the pitch control, interpolated −3.0103 dB crossings relative to the sampled in-band peak, and the index of the maximum absolute impulse sample. Peak latency excludes device and operating system delays. Responses with an unsettled final sample or more than 32 non-ground nodes are unavailable.

The THD estimate uses a coherent sine near the selected pitch. The solver discards the first 8,192 samples and evaluates harmonics 2 through 10 below Nyquist on the next 8,192. A linear model can have negligible THD even when real hardware distorts.

### Compare

Choose a pair and press **Prepare audio**. Switch between **Listen A**, **Listen B** and **Difference** during playback. The streams start together and loop for two seconds. **Match RMS** scales B for listening and subtraction. The report preserves raw RMS values, RMS of A minus B and the playback gain. A common peak limit protects playback levels. Begin at low volume.

| Pair | A | B |
| --- | --- | --- |
| Input vs output | Selected stimulus | Simulated OUT |
| Original vs modified | Original loaded values | Current slider values |
| Simulation vs Vult | Simulated OUT | Freshly compiled model output |
| SPICE vs Vult | Five steady-state tones reconstructed from stored ngspice AC points | Same tones rendered from the Vult impulse spectrum |
| Hardware vs Vult | Local output WAV after delay and calibration correction | Compiled output for the downloaded stimulus |
| Selected runs | Earlier saved netlist | Later saved netlist |

The audio test uses 48 kHz, a quarter-scale stimulus and deterministic noise. Test history re-renders matched inputs at the saved probe. It does not replay the exact live sample window. The SPICE listening mode represents five frequency points, with no transient or nonlinear information.

For a physical comparison, save the stimulus WAV, play it through the device under controlled conditions, and record its output as a standard mono 48 kHz WAV. Use at least two seconds after the leading delay, up to 24 MB. Set **Delay** in samples and **Calibration ratio** to the measured output volts per full scale divided by the input volts per full scale. Document the hardware revision, gain, load and alignment in **Setup**. The file stays local. The report includes its name and settings. A comparison alone leaves hardware at **Review**. Keep the original recording with the [physical trial](#physical-and-assistive-validation-for-circuit2dsp).

### Validate and export

**Inspector → Validation → Run validation** tests the current OUT signal with the locked compiler. The browser and compiled Vult impulse responses must agree within 0.000001 absolute error over 8,192 samples. When a matching stored netlist exists, the Vult response must also agree with ngspice to within 0.001 dB and 0.01° at 125, 500, 2,000, 6,000 and 12,000 Hz. Analog test frequencies use the bilinear map `48000 / π × tan(π f / 48000)`. This tests numerical implementation at the selected points. It does not establish broadband analog or hardware equivalence.

The index matches component IDs, pins and values at 14 significant digits. Changing a component can remove the SPICE reference. A browser-only comparison with compiled Vult reports its scope explicitly. Recognition and connectivity require separate source review. Unsupported models cannot pass compilation. Changing settings clears the active results.

- **Capture run** saves a snapshot in this tab. Capture after validation to preserve the evidence.
- **Test history** compares two runs with matching stimulus, probe and rate. Export JSON for the full history or CSV for the measurement summary.
- **Export report** downloads schema version 2 with the current snapshot and session history. It includes model settings, netlist, available Vult source, measurements, comparison settings, test scope, thresholds and errors. The independent comparison field is `ngspice_ac` only when the stored SPICE points were tested.
- **Export Vult** downloads the currently supported model. Keep the original input and Git revision with the report. Reloading clears the session.

## Contributing to Circuit2DSP

Start a focused branch from the latest `main`. Write user-facing text, documentation, code comments, new filenames, commit messages, pull requests and release notes in English. Preserve source identifiers and third-party attribution.

### Set up and verify

Follow the [local setup](#run-locally). For full verification install Make, Tesseract with English data, Chromium and the ngspice shared library (`libngspice0` on Debian). Activate the virtual environment, then run these commands from the repository root.

```sh
python -m pip install -r requirements-review.txt
npm ci
make verify
```

Set `CHROMIUM_PATH` if Chromium is outside `/usr/bin/chromium`. Run `CIRCUIT_PREFIX=1 python scripts/check_studio.py` to check the Freeforge subpath. The [project record](#verify-and-rebuild) explains the reports in `build/`.

### Prepare a change

- Include a reproducible input, expected behavior and regression test. For scans, add an ambiguous or disconnected control and check that unsafe drafts remain blocked.
- Separate extraction accuracy, simulation, compiled Vult comparisons and measured hardware evidence. Mark missing comparisons as unverified. Document the stimulus, probe, sample rate, tolerances and reference for numerical claims.
- For interface changes, test keyboard navigation, narrow screens and the exported files. Keep private uploads and generated reports out of Git.
- Stage new files and run `python .github/check-references.py` and `git diff --cached --check`. Describe the tested cases and remaining limits in the pull request. Update the [roadmap](#circuit2dsp-conversion-and-validation-roadmap) when coverage changes.

### Publish a release

Release from a verified commit on `main`. Update both npm manifests, the Studio title and release link, the README and [release notes](#release-032) together. Credit mdmarinato and retain third-party notices. Review the changes since the previous tag and confirm redistribution rights for new fixtures. Pushing a matching `vX.Y.Z` tag triggers the [release workflow](.github/workflows/release.yml). It runs the checks and publishes a source archive, standalone player and checksums. Verify the downloaded files with `sha256sum -c SHA256SUMS.txt`. Hosting has a [separate deployment procedure](#deploy-under-the-freeforge-domain).

## Circuit2DSP project record

[Coverage](#verified-coverage) · [Scan benchmarks](#degraded-scan-benchmark) · [BMC011](#bmc011-wave-animator) · [Hardware](#physical-and-assistive-validation-for-circuit2dsp) · [Accessibility](#studio-upload-audit) · [Catalog](#schematic-sources) · [Roadmap](#circuit2dsp-conversion-and-validation-roadmap)

### Verified coverage

All 11 library entries share the Studio workspace. Nine editable models have nominal ngspice references. The oscillator uses CircuitJS traces and the Wave Animator has its own pin and audio checks. See [controls and export](#adjust-a-circuit) for the two-terminal potentiometer model.

| Input | Result |
| --- | --- |
| Vector RC, series RLC, ideal Sallen-Key and two-page ladder | Graph and model checks use native KiCad or netlist fixtures. Studio compares compiled Vult with browser impulse responses and ngspice. |
| Series RLC text netlists | OUT across the grounded capacitor, resistor, or inductor yields low-pass, band-pass, or high-pass Vult. The other two elements can exchange positions in the series path. |
| Two intact RC scans at 144 DPI | Both drafts match all four pin assignments, values and reference Vult at baseline and at 85%, 70%, 55% and 40% contrast. |
| Lower resolution and rotation | Small-angle alignment and one-pixel wire offsets are handled during proposal generation. Some degraded scans still require manual OCR correction or a better source scan. See the benchmark below. |
| Open resistor pin | All eleven conditions withhold the draft. |
| Alternate RC values | The 144 DPI rotated-label fixture recovers 22 kΩ and 220 nF from pixels and exports the reference Vult after confirmation. |

The production revision passed 67 Python tests and the Chromium checks for Studio import, review, compilation, audition and export. The fixtures cover specific RC layouts. Performance on arbitrary scanned pages remains unmeasured.

#### Series RLC output models

The exporter verifies one resistor, one inductor, and one capacitor on a single path from IN through OUT to ground. It computes the transfer function as the impedance from OUT to ground divided by the total series impedance and applies the bilinear transform at 48 kHz. Series RLC band-pass and high-pass are available in the Studio picker and as text netlists. [Band-pass netlist](examples/series_rlc_band_pass.cir) · [High-pass netlist](examples/series_rlc_high_pass.cir)

The Studio verification compares the compiled Vult impulse with its browser solver and compares gain and phase with ngspice at five bilinear-mapped frequencies from 125 Hz to 12 kHz. The tests cover 300 Ω, 100 nF, and both 100 mH and 200 mH. They also check DC gain, audition, and download through Workbench.

<details>
<summary>Recognition benchmarks, test conditions and historical OCR results</summary>

### Degraded scan benchmark

The three fixtures cover low-pass, high-pass and a deliberate open resistor pin. Reports record OCR outcomes, expected and observed pin routes, alignment and Vult equality. The review checks every span again on export. Small-angle alignment rotates the preview for analysis and maps the evidence back to the uploaded page in Studio. At low resolution, additional sharpening and a straight-span check handle narrow leads and one-pixel transverse offsets. Each proposed connection still requires ink along the complete span.


| Benchmark group | Matching pin candidate sets before → after | Correct OCR fields before → after |
| --- | --- | --- |
| 72 DPI, including reduced contrast | 7 → 11 of 24 | 0 → 0 of 24 |
| 96 DPI, including reduced contrast | 22 → 24 of 24 | 4 → 4 of 24 |
| ±1° rotation | 9 → 22 of 24 | 17 → 22 of 24 |

The original ten drafts still match the reference Vult. The high-pass scan at both tested angles now adds two matching drafts. The open resistor pin blocks drafts in all eleven conditions. A pin observation measures the candidate net set, including an empty set for the deliberately disconnected pin. Full 72 DPI and 96 DPI drafts remain pending.

#### OCR in v0.3.1

The 96 DPI OCR follow-up increases correct fields from **4 to 10 of 24** across both contrast conditions and the three fixtures, with one fewer incorrect reading. It preserves all 12 verified drafts and the 11 open-pin controls. Stronger sharpening is limited to scans with adequate contrast, alongside the existing 72 DPI recovery. Independent OCR thresholds did not recover reliable 72 DPI labels. Full automatic drafts at both resolutions remain open. The online Studio includes this change.

#### Low-resolution OCR fallback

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


#### Native-resolution label cross-check

With RapidOCR enabled, incomplete low-DPI proposals get a second reading from a render at the source image's effective DPI. The render is resampled to the original preview coordinates so the Studio can show the same evidence crops. Each crop is read at two scales and two character widths. Conflicting corroborated results leave the current suggestion in place. Around 96 DPI, a stronger matching pair can correct an earlier suggestion while retaining its original readings. At 72 DPI, the cross-check fills unresolved fields only. Wire tracing and draft generation finish before this pass.

The 33-case benchmark with RapidOCR enabled compares this pass with the previous OCR pipeline:

| Effective DPI | Correct before → after | Incorrect before → after | Unresolved after |
| --- | --- | --- | --- |
| 96 | 17 → 24 of 24 | 4 → 0 | 0 |
| 72 | 1 → 6 of 24 | 0 → 0 | 18 |

The same 12 drafts match the reference Vult, all 11 open-pin cases withhold a draft, and the pin candidate sets match the previous run. The 96 DPI total includes label reads from open-pin scans that still require review. The benchmark uses controlled degradations of three fixtures. Independent physical scans remain to be measured.

#### Independent raster OCR reference

The Hidden Data Centre LPG/VCA is a separate field-reading benchmark. Its published image shows the KiCad feedback pair R5 (100 kΩ) and C2 (100 pF). The two components share the op-amp output and inverting-input nodes. The check reads four manually bounded fields at controlled reductions of the published raster. It does not infer wiring or export this active circuit. The repository also contains a 72 DPI raster PDF of a different LTspice drawing. [Published KiCad image](https://github.com/thehiddendatacentre/Single_Supply_Synth_Circuits/blob/bd3cfff1c277d348f0425132961e2a2fec6823a2/LPG_VCA/LPG_VCA.png) · [Native KiCad schematic](https://github.com/thehiddendatacentre/Single_Supply_Synth_Circuits/blob/bd3cfff1c277d348f0425132961e2a2fec6823a2/LPG_VCA/LPG_VCA/LPG_VCA.sch)

Download the pinned PNG from that source and run `python scripts/check_external_rc_fields.py /path/to/LPG_VCA.png`. The script checks its SHA-256 before running. On Tesseract 5.5.0, baseline OCR matches 4/4 fields at 144 DPI, 2/4 at 96 DPI and 1/4 at 72 DPI. A second reading directly from the low-resolution raster raises the combined coverage to 4/4 at 96 DPI by recovering both references and to 2/4 at 72 DPI by recovering `100pF`. The report shows the baseline and source readings for each crop. The upstream file is fetched separately and is not bundled.

#### Independent-layout recognition baseline

Run `make recognition-report` to generate `build/independent-scans.json`. The suite digitizes KiCad and authored RC layouts with alternate values, rotated labels, a detour, a sideways capacitor, an open connection and a crossing conflict. It uses operator-provided anchors at 144, 96 and 72 DPI. With Tesseract 5.5.0 alone, **2/12 intact cases exported using OCR labels**. Among the 48 label fields of intact cases, 11 were correct, 1 incorrect and 36 unresolved. The two cases use the KiCad fixture at 144 and 96 DPI. With optional RapidOCR, **3/12 exported using OCR labels**. Low-DPI runs include correlated variants of the same layouts. Scans from physical devices remain a separate measurement.

With reference labels supplied to simulate manual entry, **12/12 intact cases exported** with Vult identical to the vector reference. This pass uses the proposed wire paths and rechecks them through the reviewed exporter. The report records the anchor coordinates and both export outcomes for each case. Ground anchors now sit on the wire, just inside the drawn endpoint, across the authored layouts and negative controls. Both export paths blocked **6/6 negative controls** in both OCR configurations. The crossed layout reports an OUT-to-ground conflict even when the four individual pin routes are available.

| Source DPI | Exact export with OCR labels (Tesseract) | Exact export with OCR labels (Tesseract and RapidOCR) | Exact export with reference labels |
| --- | ---: | ---: | ---: |
| 144 | 1/4 | 2/4 | 4/4 |
| 96 | 1/4 | 1/4 | 4/4 |
| 72 | 0/4 | 0/4 | 4/4 |

The report's `by_dpi` section records those denominators and field outcomes at each resolution. All 16 Tesseract fields at 72 DPI were unresolved in this suite. The low-resolution review can build a draft when later OCR passes complete the fields and every pin has one proposed route. The draft still requires confirmation and the same wire checks on export.

##### Additional low-resolution layouts

The report's `held_out` section keeps a separate denominator for two new drawings and an open-ground control. It varies resolution, contrast, and tilt. The 96 DPI scans use 80% contrast. The 72 DPI scans use 65% contrast and a 0.7° tilt. The layouts exercise quarter-turn resistor labels, a compact high-pass layout, and decimal values. Each case records incorrect numeric tokens and suffixes separately from unresolved readings.

With Tesseract 5.5.0, the previous reviewer produced 0/4 exact exports from OCR labels. The wider label search and quarter-turn pass recover both 96 DPI exports. The 72 DPI cases require typed labels before confirmation. Reviewed exports match the reference for all four intact cases. Both open-ground cases stay blocked, along with the six controls in the original benchmark. The quarter-turn pass requires a reference and a value from different crops in one orientation.

##### Labels below or to the left of a symbol

When the first label search is incomplete and all pin routes are unique, the reviewer also looks below components with horizontal pins and to the left of components with vertical pins. It accepts a reference and value together when two readings agree and both words fit within the crop. At reduced resolution, the second reading uses a rendering at the source resolution. A lone value in an incomplete proposal also needs corroboration on the source grid. In the independent benchmark this left the earlier `7m` misreading of `220n` unresolved while keeping both exact Tesseract exports.

A separately drawn RC regression places the resistor labels below its body and the capacitor labels to its left. At 72 and 96 DPI, the earlier reviewer did not produce a draft. The new pass proposes `R8 68k` and `C4 47n` at both resolutions and the reviewed Vult equals the reference netlist's output. Opening the ground wire blocks the draft at both resolutions. This test uses one layout at two resolutions, with operator-provided anchors.

##### Direct source crops for small labels

For a low-resolution proposal with one route per pin, the final OCR pass can map an unresolved label box back to the source raster and enlarge it in one step. It accepts a complete field when two scale readings agree and preserves the preview coordinates used by the evidence panel. The independent-layout benchmark still exports 2/12 with Tesseract alone and 12/12 with reference labels. Both paths block all six negative controls.

A smaller-label variant of the drawn RC fixture at 96 DPI recovers `R3` through this pass. The earlier reviewer left that reference unresolved. The confirmed draft exports the Vult generated from the reference netlist with `R3 39k` and `C6 56n`. At 72 DPI this variant still has unresolved labels.

##### Locating shifted labels by their ink

When a low-resolution proposal has one route per pin and labels still need review, the reviewer searches wider regions above or to the right of each symbol. It groups dark pixels into horizontal word crops, keeps the crop coordinates as evidence, and reuses the two-scale source reader. A small baseline mark between taller strokes can indicate a decimal point. In that case an OCR reading with a missing decimal point is withheld for review.

In the shifted-label regression, the reviewer now produces an exact reviewed export for `R7 125k` and `C3 47n` at 72 DPI and for `R7 12.5k` and `C3 4.7n` at 96 DPI. Earlier OCR left at least one reference unresolved in each case. At 72 DPI the decimal variant remains incomplete. The reviewer withholds `125k` and `47n` for the labels that contain decimal points. The regression uses one drawn layout with different label values and operator-provided anchors.

##### Automatic labels at 96 DPI and reviewed export at 72 DPI

The rotated-label KiCad example now proposes all four labels at 96 DPI. Once every pin has a unique route, the fallback tests the two vertical resistor fields in separate crops. It uses a contrast-normalized resistor reference and a nearest-neighbor view of the source raster for the resistor value and capacitor reference. Each recovered field must agree across two scales. Chromium confirmed that the reviewer only needed to confirm the proposed labels and routes, after which the exported Vult matched the vector reference.

At 72 DPI, the same reference exports after the reviewer enters unreadable labels. A nearest-neighbor view locates the symbols, and the exporter checks each span against the original preview with the low-resolution ink cutoff. The same layout with an opened wire stays blocked at both resolutions. The automatic benchmark counts only proposals with no typed corrections.

##### Orthogonal wire detours

The raster reviewer can follow multiple right-angle turns when direct routing leaves a pin unresolved. It can start on a shorter lead when a bend occurs before the nominal pin position. The trace uses separate horizontal and vertical runs, excludes component bodies, and forbids turns at a four-arm crossing. The exporter verifies every span against the scan, including the initial lead. Tests cover an unmarked crossing and an open gap on the detour itself.

For the independent suite's `ground-detour` fixture, the bent wire is on the capacitor's OUT side. The ground anchor is placed inside the painted endpoint. All four pin routes match at 144, 96, and 72 DPI. Before counting detected symbols, the reviewer applies the same body proportions used for pin validation. This rejects the extra capacitor candidate formed by two legs of the detour at 96 DPI. The change brings the Tesseract-only benchmark from 6/12 to 7/12 intact cases with all four routes matched. The reviewed Vult matches the vector reference at all three detour resolutions, and cutting a leg blocks export at each resolution.

At 144 DPI, the optional RapidOCR configuration (`CIRCUIT_RAPIDOCR=1`) corroborates both missing references at two scales. With Tesseract alone, the reviewer can enter those references manually. At 96 DPI, Chromium verified that entering the four missing labels and confirming the routes exports the exact Vult reference at a 320-pixel viewport. The 18-case independent benchmark has 2/12 correct exports with Tesseract and 3/12 with RapidOCR. Both configurations block all six negative controls.

</details>

### Reviewed RC netlist

For scanned PDFs, PNG, JPEG or still GIF images, select the symbol region, then place the IN, OUT and ground anchors on their wires. When visible ink joins anchors for different nets outside the detected symbol bodies, Studio shows a conflict and withholds the export controls. Check the anchor placement and inspect the crossing. Expand a reference or value under the proposal evidence and select **Inspect crop** to see the label enlarged. Inspect the component values and wire paths. Export requires confirmation and the server checks the reviewed paths against the scanned image.

### Falstad relaxation oscillator

Select **Relaxation oscillator** in **Circuit library** in Studio. The reference overlays CircuitJS and compiled Vult traces, reports their frequency difference and links the Vult source and original CircuitJS circuit. [Falstad circuit data](fixtures/falstad/relaxation-oscillator.ctz) · [Vult model](web/references/falstad_oscillator.vult) · [Measurements](web/references/falstad-oscillator.json)

The circuit is a 5 V Schmitt trigger with a 100 kΩ / 10 kΩ positive-feedback divider. A 1 kΩ series resistor and the 99.5 kΩ active side of the potentiometer drive the 39 nF timing capacitor. The capacitor returns to the loaded midpoint of the 10 kΩ / 10 kΩ divider. The second op-amp buffers the timing node. The Vult model solves the charge and discharge of that loaded RC network in closed form and starts in steady state. Use `process(0.0)` for Audio Out and `process(1.0)` for Audio 2 with separate, synchronized instance states. Both outputs are in volts. Compile with `vultc -jscode -samplerate 48000 web/references/falstad_oscillator.vult`.

| Measurement | CircuitJS | Vult |
| --- | ---: | ---: |
| Frequency | 40.455 Hz | 40.587 Hz |
| Voltage range, Audio Out | −0.001 to 5.001 V | 0 to 5 V |
| Voltage range, Audio 2 | 0.215 to 4.785 V | 0.216 to 4.784 V |

The frequency difference is 0.33%. The phase-aligned RMS differences are 0.074 V on Audio Out and 0.008 V on Audio 2. CircuitJS was sampled through its timestep API at both audio output nodes, using the supplied circuit and its 15.625 µs maximum timestep. Both traces exclude startup and average cycles aligned at rising edges. The checked measurement file supports offline regression tests. For a fresh CircuitJS capture, run `node scripts/check_falstad_oscillator.cjs --capture` with Chromium and network access. Then run `node scripts/check_falstad_oscillator.cjs` to verify the checked report using the locked Vult compiler. [CircuitJS upstream](https://github.com/sharpie7/circuitjs1)

### Korg Monotron Delay

Open **Monotron Delay** in the library, then choose **Inspect source branch** for the audit and the POC 00 player.

The instrument is a behavioral player. The electrical audit covers the R71/C21/R73 branch and its open-wire control. Prepare the official PDF with the command below. Full schematic recovery and electrical validation of the complete instrument remain open.

### Circuit record and audio comparison

The BMC011 view renders the existing catalog record as three independent evidence axes and downloads a JSON projection. The record includes the original schematic revision and fingerprint, hashes for the returned netlist and Vult, and the same stimulus shown next to the generated audio. Scan import hashes the matched netlist returned by the service.

The [Studio comparison tools](#studio-measurements-and-validation) use active circuit settings or selected captures. The hardware mode requires a local WAV and manual alignment. [Physical capture and assistive testing](#physical-and-assistive-validation-for-circuit2dsp)

### Hosting

The Studio page can run from a static host for the built-in examples and text netlists. Full PDF recognition, local OCR, confirmed scan review and Vult generation use the Python service. To publish the complete workflow, run that service on an application host and serve both the UI and API from the same origin. A Cloudflare Tunnel can route a public hostname to that service. GitHub Pages can host the static examples.

### Verify and rebuild

Install Tesseract, Chromium and the ngspice shared library (`libngspice0` on Debian 13). In the project's virtual environment, run:

```sh
python -m pip install -r requirements-review.txt
npm ci
make verify
```

The Circuit2DSP check requires Playwright for Node, Chromium and the ngspice shared library. Playwright is pinned in package-lock.json. Chromium defaults to `/usr/bin/chromium` and can be set with `CHROMIUM_PATH`. It compares 48 kHz impulse responses from the browser solver and compiled Vult, and checks gain and phase against ngspice for the loaded RC ladder, the three series RLC outputs, the ideal Sallen-Key model, and the isolated Korg branch. See the [48 kHz verification record](https://github.com/mdmarinato/circuit2dsp/blob/v0.1.0/PROJECT.md#circuit2dsp-verification-at-48-khz).

Run `make fidelity-report` for electrical measurements only. The default output is `build/rc-fidelity.json`. It measures 10 kΩ and 100 nF RC low-pass and high-pass filters at 48 kHz. It includes analytical responses, compiled Vult, and ngspice at nominal and bilinear-mapped frequencies. A 1% resistance mutation verifies that the comparison detects an implementation change. [Studio upload audit](#studio-upload-audit)

The CI runs the same `make verify` command. It checks the tracked lab in memory and writes the scan report to `build/degraded-scans.json` by default. Set `SCAN_REPORT` to use a different path.

To intentionally regenerate the lab, run `python scripts/build_lab.py --compiler node_modules/.bin/vultc`. The lab build regenerates the tracked `web/monotron.html` using the locked Vult compiler. It links to the official reference PDF and embeds the exact compiler input and generated JavaScript. Playback requires only the HTML and a browser.

#### Experimental CLI validation

The staged CLI writes `vultgen/validation_report.json` under the output directory. A SPICE trace alone leaves the block `unverified`. The generic runner still needs a Vult testbench with matching stimuli and outputs. It exits with a nonzero status when a block lacks measurements, a comparison fails or no eligible blocks run. Only measured comparisons count toward the report totals. Use `scripts/check_studio.py` for the supported Studio models.

### Project map

| Path | Purpose |
| --- | --- |
| `app.py`, `circuit2dsp/converter.py`, `circuit2dsp/circuit_graph.py` | HTTP routes, PDF ingestion, shared netlist graph and RC code export |
| `circuit2dsp/vector_rc.py`, `circuit2dsp/rc_ladder.py`, `circuit2dsp/second_order.py` | Vector RC recognition, wire tracing, and two-stage RC export with an optional variable resistor, RLC and Sallen-Key export |
| `circuit2dsp/vector_kicad.py` | Default-color KiCad RLC and ideal Sallen-Key recognition and pin provenance |
| `web/circuit-studio.html`, `web/studio.css`, `web/audit.js` | Browser solver, Studio layout and session test log |
| `circuit2dsp/monotron_audit.py`, `fixtures/monotron/` | Scoped Korg pin audit, reference annotation and schematic crop |
| `circuit2vult/` | General reference extraction, block classification and Vult generation |
| `examples/`, `fixtures/` | End-user samples and ground-truth inputs for verification |
| `scripts/`, `tests/` | Reproducible lab build, regression tests and browser verification |

### Engineering baseline

| Stage | Current implementation | Coverage and limits |
| --- | --- | --- |
| Intake, extraction, and review | `app.py` and `circuit2dsp/converter.py` connect upload and analysis. `circuit2dsp/vector_rc.py`, `circuit2dsp/vector_kicad.py`, `circuit2dsp/scan_terminals.py`, and `scripts/review_raster_rc.py` interpret geometry, pins, and text in supported workflows. | Tests cover crossings, junctions, rotation, open pins, OCR, and KiCad export variants. Low-resolution and independent layouts exercise alternate values and sources. |
| Circuit graph and generation | `circuit2dsp/circuit_graph.py` reads and serializes the graph. `circuit2dsp/rc_ladder.py`, `circuit2dsp/second_order.py`, and `circuit2dsp/parallel_rc.py` implement bounded families. Experimental `circuit2vult/` extracts parts and nets, classifies blocks, and includes SPICE, MNA, templates, and validation. | Netlists, PDFs, and reviewed graphs have regression cases. General block-level MNA integration is partial. Pultec and LA-2A stages need specific topologies and references. |
| Verification and repeatability | `scripts/spice_decks.py` builds reference decks. The Studio tests compare gain, phase, and impulse responses. BMC011 and Falstad have dedicated trials. | The tests cover documented cases and stimuli. Shared electrical reporting beyond RC and paired hardware comparisons remain open. `make verify` serves local and CI runs. |
| Catalog and listening | `database/circuits/<id>/record.json` stores provenance and verification. `circuit2dsp/circuit_catalog.py` supplies the Studio list. `web/circuit-studio.html` and `web/workbench.html` provide playback and review. | BMC011 is the current end-to-end module. The catalog separates verification axes and supports generated stimuli when reference audio is unavailable. |

#### Monotron scope

| Block or path | Source |
| --- | --- |
| VCO and LFO | Generation and modulation templates in `circuit2vult/vultgen/templates.py`. |
| VCF and amplification | Behavioral filter and amplifier templates with model-specific parameters. |
| Delay and power | PT2399 behavioral template and bias reference. |
| Routing and controls | Instrument template and `web/player-entry.vult`. SHA-256 selects the reference PDF for the experimental pipeline. |
| R71/C21/R73 | Independent electrical audit in `circuit2dsp/monotron_audit.py`. Graph and netlist paths emit identical Vult for the intact branch. The open-wire control blocks netlist export. Studio compares the isolated branch against ngspice. |

See the [integrated Studio direction](#integrated-studio-direction) for planned work on upload, measurements, recognition, and the circuit record.

### Dependency licenses

Original Circuit2DSP code uses the [MIT License](LICENSE). Before packaging, retain version-specific dependency notices and verify redistribution rights for Korg schematics, their reproductions and external fixtures.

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

For an application-only update, run [the deploy script](scripts/deploy-vps.sh) as the account that owns the service checkout and can restart `circuit2vult.service` through sudo. Pass the full commit SHA and its Git ref. The script reads the checkout path from the unit, requires the commit to equal the fetched ref, restarts the service and checks the loopback Studio API. It compares deployed assets byte for byte, compiles the switched RC ladder at 50%, exports an intact RC scan and checks that an open-wire scan withholds an OCR draft. If the update fails, it restores the previous checkout and restarts the service. The installed Python, Node and Tesseract dependencies are required.

```sh
bash scripts/deploy-vps.sh "$revision" "$ref"
```

Run the application server (`app.py --port 3010`) under a separate systemd service using a dedicated unprivileged account and the checkout as its working directory. Keep the listener on loopback. In Cloudflare Tunnel, add a tunnel origin hostname pointing to `http://127.0.0.1:3010`. Restrict the origin hostname to the Worker using Cloudflare Access and a service token, supplied to the Worker as secrets.

In the existing freeforge Worker, forward just `/circuit2vult` and `/circuit2vult/*` before the asset fallback. Add both patterns to `assets.run_worker_first`, retaining `/oracle-health`. Redirect `/circuit2vult` to `/circuit2vult/` on the public host. For requests under `/circuit2vult/`, forward the original method, body, query and path to the fixed tunnel origin. Set the two Access headers from Worker secrets and use manual redirect handling. The Circuit2DSP README can carry the public link after verification.

Verify the existing freeforge homepage and health response alongside a vector upload and raster OCR review at the public path. The same path can be tested locally with `CIRCUIT_PREFIX=1 python scripts/check_studio.py`.

### Deployment history

The live Circuit2DSP Studio runs on the Oracle VPS behind a Cloudflare Tunnel. The Freeforge Worker routes Studio and API requests to the tunnel. The current public address and the legacy Freeforge path both responded after deployment. [Live Studio](https://circuit2dsp.mdmarinato.dpdns.org/) · [Freeforge Worker](https://github.com/mdmarinato/freeforge) · [Legacy address](https://freeforge.mdmarinato.workers.dev/circuit2vult/)

On December 14, 2026, the VPS moved from `ee3a549` to `bf77678`. The public Studio assets matched the revision and a two-run JSON export passed.

On December 9, 2026, production moved from `ae0e178` to `92333d8` from `codex/circuit2dsp-foundation`. The VPS runs `circuit2vult.service` on loopback port 3010. After deployment, the public API returned the Studio catalog, recognized and exported the intact high-pass RC scan as Vult, and withheld the draft for the open-wire scan. Use the [deployment procedure](#deploy-under-the-freeforge-domain) for future application updates and repeat those public checks. [Deployed commit](https://github.com/mdmarinato/circuit2dsp/commit/92333d8fa1d8185799a5e031b3ef15a95daaf6db) · [Revision checks](https://github.com/mdmarinato/circuit2dsp/actions/runs/48396116176)

The origin hostname also accepts public requests. Routing it exclusively through the Worker requires an Access policy and service credentials.

## BMC011 Wave Animator

The Barton master list names this module **BMC011 — WAVE ANIMATOR** under *Analog projects*. The module page uses **BMC11 Waveform Animator**. Three LFOs modulate one audio input, and the circuit sums the three cells into one output. [Master list](https://www.bartonmusicalcircuits.com/synthstuff.html#master) · [Analog category](https://www.bartonmusicalcircuits.com/synthstuff.html#analog) · [Module page](https://www.bartonmusicalcircuits.com/saw/index.html)

### Source material

- The original board photo and schematic support board and circuit inspection. [Board photo](https://www.bartonmusicalcircuits.com/saw/pic.jpg) · [Manual and schematic](https://www.bartonmusicalcircuits.com/saw/documentation.pdf)
- The manufacturer's recordings vary the controls and input frequency during playback. [Sawtooth](https://www.bartonmusicalcircuits.com/mp3s/waveansaw.wav) · [Triangle](https://www.bartonmusicalcircuits.com/mp3s/waveantri.mp3) · [Sine](https://www.bartonmusicalcircuits.com/mp3s/waveansin.mp3)
- The nominal model uses three cells and a ±12 V supply. [Pin-level netlist](fixtures/barton/bmc011-pins.cir) · [Vult model](web/references/bmc011_wave_animator.vult) · [Catalog record and checksums](database/circuits/bmc011/record.json)

<a name="auditoria-pino-a-pino"></a>

### Pin-level audit

When the uploaded PDF matches the April 8, 2013 Barton manual byte for byte, the Studio recognizes its SHA-256 and returns the audited SPICE netlist, Vult code and four seconds of WAV audio from the compiled code. This path uses the verified pin mapping for the known PDF. Compatible scans follow the workflow below.

| Component | PDF evidence |
| --- | --- |
| TL072, page 3 | Pins 1–3 are the inverted output `negin`, the inverting node with 100 kΩ from IN and 47 kΩ of feedback, and GND. Pins 5–7 are GND, the three-cell sum with 220 kΩ of feedback, and the output before the 1 kΩ resistor. |
| TL074, page 3, one per cell | Pins 1–3 are comparator output, triangle and IN. Pins 5–7 are GND, local summing node and mixer output. Pins 8–10 are triangle, integrator node and GND. Pins 12–14 are Schmitt threshold, GND and Schmitt output. |
| Cell, pages 3 and 5 | The comparator output feeds the 120 kΩ resistor and the 1N4148 anode. The cathode, triangle, inverted signal, −12 V offset and feedback reach the local summing node. Each output passes through 330 kΩ before the final sum. The integrator uses a 100 nF capacitor. Terminals 1 and 2 of the 1 MΩ pot are tied together in the 10 kΩ/220 Ω divider. |
| Power, pages 4 and 5 | TL072 pins 8 and 4 are positive and negative. TL074 pins 4 and 11 are positive and negative. J1 pin 1 is positive, pins 2–3 are GND and pin 4 is negative. X1 pins 9–10 are positive, pins 3–8 are GND and pins 1–2 are negative. R32 and R33 are 10 Ω, with two 10 µF capacitors and eight 10 nF capacitors. |

The SPICE export includes a test stimulus and load. The WAV uses the behavioral Vult model with three nominal positions defined by resistance. Validation against a matched hardware recording is pending.

Run the automated Chromium upload check from the repository root:

```sh
BMC011_PDF=/path/to/documentation.pdf python scripts/check_studio.py
```

### Scan conversion

Upload the full third page in color as a single-page PDF, PNG or JPEG. The reader locates the six amplifier symbols, distinguishes their positive and negative inputs and follows the colored segments and junctions. The conversion profile verifies the nominal labels and compares measured component connections with the audited netlist. A matching graph enables the Vult export. The other manual pages supply the power pins and the three copies of the cell. The compiled Vult model generates four seconds of WAV audio with a 110 Hz sine wave at 3 V peak.

| Validation | Result |
| --- | --- |
| Six amplifier symbols | All 18 terminals found across 12 localization variants at 72 and 96 DPI |
| Nominal color conversion | 18 of 18 PNG, JPEG and rasterized PDF cases at 72 and 96 DPI, rotated −1°, 0° and +1° |
| Rejection cases | An open pin, short, missing polarity mark or missing value sends the scan to review |
| Simulated behavior | 0.0044 V RMS mixer error and less than 0.04% difference in all three LFO frequencies |
| Matched hardware audio | Pending. The manufacturer's demos support timbre comparisons. |

The catalog lists this module as a test reference. This profile covers the geometry of the audited revision. Board photos, alternate layouts and full grayscale recognition require separate validation.

```sh
python scripts/check_bmc011_scan_conversion.py documentation.pdf --studio-fixture /tmp/bmc011-scan.pdf
BMC011_PDF=documentation.pdf BMC011_SCAN_PDF=/tmp/bmc011-scan.pdf python scripts/check_studio.py
python scripts/check_bmc011.py --audio-dir database/circuits/bmc011/local
```

## Physical and assistive validation for Circuit2DSP

### BMC011 paired capture

Pin wiring, simulation, the exact manual, and compatible scans have reproducible checks. The record keeps Hardware pending until a paired capture documents the stimulus, output, and settings. Public demos provide listening context. [BMC011 evidence](#bmc011-wave-animator)

1. Use a physical unit and an interface rated for the measured input and output voltages. Follow the power requirements for the board revision. Record revision, supply, output, control positions, and load. Measure interface loopback level and noise.
2. Capture input and output simultaneously. To reproduce the example, use a 110 Hz sine at 3 V peak **at the module**, nominal control settings, and at least 4 seconds of usable audio at 48 kHz. For other conditions, record them and render the model accordingly.
3. Document calibration, gain, offset, and alignment. Compare calibrated output in volts. Use waveform, spectrum, and LFO metrics when supported by the signals. Keep listening gain separate. Save file hashes and the model version.
4. Add the trial and its limits to the circuit record. The [Studio WAV tool](#compare) is limited to supported linear models. Preserve the complete BMC011 recording and analyze it separately.

### Monotron Delay complete circuit

The Studio and Chromium/ngspice suite reproduce the R71/C21/R73 audit and open-wire control. Full validation starts with a reviewed netlist for each block. Record components, supplies, controls, interconnections, and initial conditions. Check oscillator, modulation, filter, delay, and output against suitable references before checking the complete chain. A physical trial needs a unit, captured input and output, and documented settings. POC 00 remains a behavioral player. [Monotron scope](#monotron-scope)

### Device and screen reader checks

Run `python scripts/check_studio.py` after installing the test dependencies. Chromium and axe-core 4.10.3 check eight states at 320 px, including the library, oscillator, switched ladder and scan review. Keyboard tests exercise the load switch, capacitor selector and navigation to unresolved fields. [Studio audit](#studio-upload-audit)

On a physical device, test file selection and coordinate review with the on-screen keyboard, touch, zoom, and orientation changes. Repeat with VoiceOver or TalkBack and record focus, control names, and announcements during import, review, and export. Include the device, version, and reproduction steps.

## Studio upload audit

The initial audit used Chromium 156.0.8078.79 with the Python service at 320, 390, 768, and 1280 px. It covered the default example, a vector RC PDF, and an open-pin high-pass scan. The upload control was activated by keyboard and Playwright supplied the fixtures.

| Finding | Observation | Fix |
| --- | --- | --- |
| Overflow at 320 px | The example picker increased the scrollable width to 345 px. Other tested viewports matched their expected widths. | Constrain the picker and review report field. The Studio test checks reflow with review open and closed. |
| Review action far from the upload message | The scan needed review while focus stayed at the upload control. The review section opened with Enter after it received focus. | Place **Open Manual review** beside the status and move focus to the review section on activation. |
| Pointer-only probe | SVG nodes required a click. | Provide a native node selector and keyboard selection in the diagram, synchronized with pointer selection. |
| Oscilloscope overlap | The canvas was positioned over the diagram. | Place the scope below the diagram and label both signals. |

### Prototype integration

The [Studio](web/circuit-studio.html) incorporates the graphite palette, visible focus, higher contrast for selected controls, and accessible tabs navigated with arrow keys, Home, and End. The diagram provides a text description of connections. Select a node in the diagram with an arrow key and Enter or Space. One node is in the Tab order, and the native picker provides an equivalent interaction.

The upload panel identifies the file, checks the 10 MB limit and incompatible formats, and offers actions based on the result. It shows indeterminate progress while the service is processing. The browser aborts canceled requests and ignores stale responses. Processing already started on the server can continue. The scan form accepts typed coordinates for the region and anchors.

Chromium coverage includes keyboard activation, upload cancellation, oversized and incompatible files, direct access to review, and reflow at 320 px. The required axe run covers the initial Studio, active comparison, manual review, unresolved scan value, BMC011 record, library dialog, oscillator outputs and switched RC ladder. Physical-device touch, camera capture, screen readers, 400% zoom, and remaining WCAG criteria need separate evaluation. [Assistive testing protocol](#physical-and-assistive-validation-for-circuit2dsp)

In a scan review with an unresolved value, **Go to next label** focuses the first incomplete or invalid field and the status names it. Repeated OCR readings for the same coordinates share an inspection button. The Chromium test checks keyboard focus, narrow-screen reflow, and the export gate after an edit. The axe check covers the proposal form with an unresolved value and its touch targets.

## Schematic sources

Barton Musical Circuits is the primary source for the Circuit2DSP conversion catalog. Pick individual modules from its master list, in any order, and create a record only when work starts. Other sources and the Monotron are secondary references. [Machine-readable catalog](database/schematic-sources.json) · [Real-file intake checks](#real-file-intake-checks)

Start with native schematics when available. Link PDFs, photos and verified transcriptions to the same design and revision. For each collected item, record the source URL, source revision or archive date, SHA-256, format, author, reuse terms and the evidence for those terms. Keep an OCR transcript tied to its input image and record whether a person verified it.

Entries marked `unreviewed` are links for consultation. Collection for republication or training requires an item-level rights review. Keep independently verified circuits and their derived renderings together when assigning training and evaluation splits.

### Circuit records

Use `database/circuits/<id>/record.json` and a dedicated section in this guide for each design revision. Link only the exact manuals, photos and audio used for the module in work. For a simulation, start with the [RC low-pass record](database/circuits/rc-low-pass/record.json). Set the functional category and mode under `studio`. Put one complete netlist between `.netlist` and `.end`. Enable `spice` only for reviewed AC decks with an OUT terminal. Place additional models, netlists, validation evidence and redistributable audio in the corresponding circuit directory as needed.

Run `python scripts/build_library.py` in the development environment after editing records. Commit the generated `web/library.js` alongside them. The script measures the marked netlists using libngspice. CI rebuilds the index in memory, compares numerical references and tests each marked model against compiled Vult. The hosted app reads the index without installing ngspice on the server.

For a physical module, use the [BMC011 record](database/circuits/bmc011/record.json) as the version 1 template.

- **Identity and origin** use separate fields for `id`, `name`, `designer`, `type`, `source_id`, and `site`. Record the official ID, project name, source category and master index in `source_listing`.
- **Media** use `photo` and `documentation`. Add `reference_audio` only when original demos are available. The example and conversion can run with a generated test input regardless of demo availability. Record each original URL, local relative path, checksum and available reuse terms. Store consultation copies under the circuit's ignored `local/` directory. The Studio links to the originals.
- **Conversion** records the input matching method, repo-relative SPICE and Vult paths, and the local WAV path and stimulus settings. Keep the Vult model, runnable SPICE deck and render command tracked. The Studio renders the WAV from the compiled Vult model.
- **Validation** records independent results for pin audit, simulation, Studio upload/playback, automatic topology extraction and paired physical audio. Use `passed` or `pending` with links to evidence and the test input.
- **Studio listing** uses `example.listed` and `example.status`. Use `reference` for a working example still in testing. The Studio lists a `validated` entry only after all five checks pass. Register its conversion in `ConverterHandler.circuit_examples` to make it playable.

The BMC011 local folder contains the front-panel photo, exact manual, three original demos and the generated WAV. The generated preview can be rebuilt with `python scripts/check_bmc011.py --audio-dir database/circuits/bmc011/local`.

## Real-file intake checks

The files below were submitted to the local Studio circuit-graph endpoint with intake details enabled. SHA-256 fingerprints identify the versions tested. The original files were fetched for the check and are linked below.

### Verified source paths

- The CatGirl Synth index links both CGS48 and CGS52. Their project pages link the board photo and schematic served by the wiki's image CDN. [CGS index](https://sdiy.info/wiki/CatGirl_Synth) · [CGS48 project](https://sdiy.info/wiki/CGS_VCO) · [CGS52 project](https://sdiy.info/wiki/CGS_simple_wave_folder)
- The Haralds Werk VCO index links the two projects, whose pages embed their respective PNG schematics. [VCO index](https://haraldswerk.de/index_VCO.html) · [VCO III/IV](https://haraldswerk.de/VCO/VCO_III_IV/VCO_III_IV.html) · [Harmonic Oscillator](https://haraldswerk.de/VCO/Harmonic_Oscillator/Harmonic_Oscillator.html)
- The Barton synth module index links to each module directory, which provides its `documentation.pdf`. [Module index](https://www.bartonmusicalcircuits.com/synthstuff.html) · [4046 Shaper](https://www.bartonmusicalcircuits.com/4046/index.html) · [Waveform Animator](https://www.bartonmusicalcircuits.com/saw/index.html)

### Intake results

| Source and sample | File | Intake result |
| --- | --- | --- |
| [CatGirl Synth CGS48 VCO board photo](https://sdiy.info/wiki/File:Cgs_photo_cgs48_vco.jpg) | JPEG, 600 × 209 | Preview opened. A board photo requires a matching schematic or verified netlist. |
| [CatGirl Synth CGS52 Simple Wave Folder schematic](https://sdiy.info/wiki/File:Cgs_schem_cgs52_folder.gif) | GIF, 337 × 227 | Preview opened with manual review available. |
| [Haralds Werk VCO IV, diagram A](https://haraldswerk.de/VCO/VCO_III_IV/VCO_IV_401_A_schematic.png) | PNG, 1200 × 827 | Preview opened with manual review available. |
| [Haralds Werk Harmonic Oscillator, diagram A1](https://haraldswerk.de/VCO/Harmonic_Oscillator/VCO_Harmonics_110_A_schematic_01.png) | PNG, 1200 × 828 | Preview opened with manual review available. |
| [Barton 4046 documentation](https://www.bartonmusicalcircuits.com/4046/documentation.pdf) | PDF, six pages | Page types identified and the first raster page previewed. No circuit exported. |
| [Barton Saw documentation](https://www.bartonmusicalcircuits.com/saw/documentation.pdf) | PDF, six pages | Page types identified and the first raster page previewed. No circuit exported. |

These six files exercise intake and preview. A separate controlled RC scan verifies image proposal, wire review and Vult export. The six external circuits remain recognition targets.

| Sample | SHA-256 |
| --- | --- |
| CGS48 | `72902e5bf8e252ca9bef1f3b4774587ffb80996f98c7cb273b8d7a46f116603f` |
| CGS52 | `c9662e7e1fac7d9db67fca6dcef5abc6741edb44904c66dfe64139fe96ab21ee` |
| VCO IV A | `f48717f999fa3b2055f9a847fdd6754219a5feeb4068b00b065fc6f6919f1fa0` |
| Harmonic Oscillator A1 | `795e360bad23255d75b47ac2e656a2dd5dc27cd0b4c903dd180f49126be2ba0f` |
| Barton 4046 | `5e74d874fa6ddc2300a8e80934b3c19cfd439384a67debb42efdd59b9f002685` |
| Barton Saw | `b28df70e9a4a30c0a59aa4bf2ac4c25da1956ca74bc7d3fda2439e84a0226060` |

## Circuit2DSP conversion and validation roadmap

The workflow is **upload → convert → listen and download Vult**. Preserve circuit behavior under the same measured conditions. Expose the netlist and the evidence behind the result. Manual review can resolve missing values or connections when there is sufficient information.

### General-purpose conversion

The goal is to accept arbitrary analog, digital, and mixed-signal designs and generate Vult when their behavior can be modeled and verified. File recognition and DSP coverage can expand independently. When a design reaches a modeling limit, preserve its recognized graph and evidence and identify the unsupported part or behavior that blocks export.

Use the same graph and review workflow for user uploads and reference cases. Add support by component model, circuit behavior, or input capability. Keep design-specific models and source matching scoped to their examples. Test each reusable capability on independently drawn circuits before claiming wider support. See [verified coverage](#verified-coverage) for the current limits.

### Status and next work

Start from `main` and follow the [contribution guide](#contributing-to-circuit2dsp). Reproduce the [independent scan baseline](#independent-layout-recognition-baseline) with `make recognition-report`.

| Status | Work |
| --- | --- |
| Delivered | All library entries share one workspace. The two-stage RC ladder accepts one variable resistor with a controllable Vult export. [Studio controls](#adjust-a-circuit) |
| Delivered | Studio uploads, audition and Vult export for the verified RC, series RLC and ideal Sallen-Key circuits. A searchable library, contextual Inspector and [measurement tools](#studio-measurements-and-validation) share the active circuit. [Verified coverage](#verified-coverage) · [Audio comparison](#circuit-record-and-audio-comparison) |
| Delivered | Reviewed export matches the reference on 12/12 independent RC cases. Six controls cover open wiring and conflicting anchors. [Independent scan results](#independent-layout-recognition-baseline) |
| Delivered | OCR can read labels below or to the left of symbols in the independent offset-label regression at 72 and 96 DPI. A source-grid check withholds an uncorroborated value. [Label placement regression](#labels-below-or-to-the-left-of-a-symbol) |
| Delivered | Direct source crops recover a missing reference in a small-label RC case at 96 DPI and improve the manually bounded OCR benchmark on a published KiCad drawing. [Source crop results](#direct-source-crops-for-small-labels) |
| Delivered | Ink-based localization finds shifted labels at 72 and 96 DPI in a drawn RC regression. A decimal-ink check keeps ambiguous values in review. [Shifted-label results](#locating-shifted-labels-by-their-ink) |
| Delivered | Series RLC netlists support low-pass, band-pass, and high-pass outputs validated against ngspice and the Studio solver. [Model verification](#series-rlc-output-models) |
| Delivered | Scan review consolidates repeated crops and provides keyboard access to the next field that needs correction. Chromium and axe cover the incomplete review at 320 px. [Studio audit](#studio-upload-audit) |
| Delivered | Two additional layouts export with OCR labels at 96 DPI after wider localization and quarter-turn label recovery. The separate benchmark records numeric token and suffix errors and blocks both open-ground controls. [Additional layouts](#additional-low-resolution-layouts) |
| Next | Run generated Vult and SPICE under matched stimuli in the experimental CLI. Keep missing comparisons unverified. [CLI behavior](#experimental-cli-validation) |
| Next | Improve recognition on the 72 DPI cases that combine low contrast and tilt. Keep the reviewed exports exact and compare the results with independent scans. [Recognition benchmark](#independent-layout-recognition-baseline) |
| Next | Evaluate upload, review and listening on physical devices and with assistive technology. Gather calibrated paired BMC011 captures for hardware validation. [Validation protocol](#physical-and-assistive-validation-for-circuit2dsp) |
| Candidate | Extend shared support for sheet hierarchy, nonlinear components, digital timing, and mixed-signal interfaces as independently verified examples become available. |

### Inputs

| Input | Conversion path | Required evidence |
| --- | --- | --- |
| Netlists in CIR, NET, SP, SPICE, NETLIST, or TXT | Interpret text, units, models, and subcircuits | Topology, parameters, supply, input, and output |
| Markdown | Locate an unambiguous netlist block or linked file | Netlist and available dependencies |
| Vector or text PDF | Preserve native lines, symbols, and text | Junctions, pins, hierarchy, pages, and cross-references |
| Scanned PDF, PNG, JPEG, or static GIF | Correct orientation and reconstruct the netlist from labels, symbols, and wires | Values and connections consistent with the schematic |
| Schematic or board photo | Account for perspective and glare. Compare board sides with the pinout and parts list | Trace continuity, vias, orientation, and pinout. Internal layers and firmware need supporting evidence. |

These inputs describe the roadmap. Current format and topology coverage is recorded separately. [Project record](#verified-coverage) · [Image and text intake](https://github.com/mdmarinato/circuit2dsp/pull/31)

### From input to code

1. Identify the content and relevant pages. Prefer native text and geometry and preserve provenance for each observation.
2. Build a graph with components, pins, nodes, values, units, and supporting evidence. Distinguish crossings from junctions, check supplies, and flag ambiguous values. Add OCR passes when measurement shows a benefit.
3. Validate the graph against pinouts and electrical rules. Block automatic export for material open pins, inconsistent connections, or missing models. Locate uncertainties in the input. Treat external schematic readers as sources of proposals and require source evidence for each accepted pin, value, and suffix.
4. Simulate the reviewed circuit in ngspice and compare compiled Vult against it. Check DC operating points, small-signal response, and transient behavior where relevant. Record device models and approximations so agreement with SPICE can be scoped to the reference circuit and conditions. For digital circuits, check levels, vectors, state, reset, clock, timing, and firmware where applicable. Verify hybrid blocks and their interactions.
5. Render with the same stimulus, amplitude, frequency, settings, supply, initial state, load, and sample rate as the reference. Measure each output separately and disclose DC removal or listening gain.

### Criteria for a 1:1 claim

| Layer | Acceptance criterion |
| --- | --- |
| Circuit | Match components, values, polarity, and the pin-level graph, including supply, controls, and outputs. Equivalent node names are acceptable. |
| Code | Compile and run Vult with reproducible stimuli, nominal settings, extremes, and input/output conditioning. |
| Behavior | Compare against independent simulation and a physical capture when available. Measure relevant amplitude, offset, frequency, transients, and spectra. Digital state transitions must match within a defined timing window. |
| Audio | Compare captures with known stimulus and settings. State the error, alignment, and predeclared tolerance for each output. Compare distributions and spectra for noisy or stochastic parts. Demos with unknown settings can support a listening comparison. |
| Automation | Run representative files from upload through audio and code generation. Report correct results, errors, and abstentions with denominators. |

Publish examples with provenance, netlist, Vult, stimulus, and measured results. Identify handwritten reference models and converter-supported circuits.

### Source catalog and recognition

- Select references from the catalog and other sources by the capability each design can exercise. Preserve official identity and category, technical classification, revision, dependencies, and file rights. [Source catalog](#schematic-sources)
- Review each module's schematic and pinout, save a reference netlist, and prepare test cases. Distinguish consultation rights from redistribution and training rights. Record photos or examples with known conditions when available. Generated stimuli support conversion and testing without reference audio.
- Measure 96 and 72 DPI degradation with tilt, noise, and compression. Add independent layouts and physical photos. Separate development and evaluation by circuit family before degrading the inputs. Track symbols, fields, pins, wires, and review corrections. Keep user uploads out of training by default.
- Preserve the controlled scan benchmark and publish separate results for full modules and independent layouts. [Degraded scan benchmark](#degraded-scan-benchmark) · [Independent-layout benchmark](#independent-layout-recognition-baseline)
- **BMC011 reference:** the Wave Animator supports compatible color signal-page scans of the audited revision. Physical validation requires a paired capture. [Module guide](#bmc011-wave-animator) · [Record](database/circuits/bmc011/record.json)

### Integrated Studio direction

Keep the active circuit, controls and validation evidence together. Extend coverage through reproducible fixtures, independent comparisons and documented limits. Prioritize physical validation and assistive technology testing before making broader fidelity or accessibility claims.
