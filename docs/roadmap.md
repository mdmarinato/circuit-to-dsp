# Circuit2DSP conversion and validation roadmap

The workflow is **upload → convert → listen and download Vult**. Preserve circuit behavior under the same measured conditions. Expose the netlist and the evidence behind the result. Manual review can resolve missing values or connections when there is sufficient information.

## General-purpose conversion

The goal is to accept arbitrary analog, digital, and mixed-signal designs and generate Vult when their behavior can be modeled and verified. File recognition and DSP coverage can expand independently. When a design reaches a modeling limit, preserve its recognized graph and evidence and identify the unsupported part or behavior that blocks export.

Use the same graph and review workflow for user uploads and reference cases. Add support by component model, circuit behavior, or input capability. Keep design-specific models and source matching scoped to their examples. Test each reusable capability on independently drawn circuits before claiming wider support. See [verified coverage](project.md#verified-coverage) for the current limits.

## Status and next work

Start from `main` and follow the [contribution guide](../CONTRIBUTING.md). Reproduce the [independent scan baseline](project.md#independent-layout-recognition-baseline) with `make recognition-report`.

| Status | Work |
| --- | --- |
| Delivered | All library entries share one workspace. The two-stage RC ladder accepts one variable resistor with a controllable Vult export. [Studio controls](studio.md#adjust-a-circuit) |
| Delivered | Studio uploads, audition and Vult export for the verified RC, series RLC and ideal Sallen-Key circuits. A searchable library, contextual Inspector and [measurement tools](studio.md) share the active circuit. [Verified coverage](project.md#verified-coverage) · [Audio comparison](project.md#circuit-record-and-audio-comparison) |
| Delivered | Reviewed export matches the reference on 12/12 independent RC cases. Six controls cover open wiring and conflicting anchors. [Independent scan results](project.md#independent-layout-recognition-baseline) |
| Delivered | OCR can read labels below or to the left of symbols in the independent offset-label regression at 72 and 96 DPI. A source-grid check withholds an uncorroborated value. [Label placement regression](project.md#labels-below-or-to-the-left-of-a-symbol) |
| Delivered | Direct source crops recover a missing reference in a small-label RC case at 96 DPI and improve the manually bounded OCR benchmark on a published KiCad drawing. [Source crop results](project.md#direct-source-crops-for-small-labels) |
| Delivered | Ink-based localization finds shifted labels at 72 and 96 DPI in a drawn RC regression. A decimal-ink check keeps ambiguous values in review. [Shifted-label results](project.md#locating-shifted-labels-by-their-ink) |
| Delivered | Series RLC netlists support low-pass, band-pass, and high-pass outputs validated against ngspice and the Studio solver. [Model verification](project.md#series-rlc-output-models) |
| Delivered | Scan review consolidates repeated crops and provides keyboard access to the next field that needs correction. Chromium and axe cover the incomplete review at 320 px. [Studio audit](audit/studio-upload.md) |
| Delivered | Two additional layouts export with OCR labels at 96 DPI after wider localization and quarter-turn label recovery. The separate benchmark records numeric token and suffix errors and blocks both open-ground controls. [Additional layouts](project.md#additional-low-resolution-layouts) |
| Next | Run generated Vult and SPICE under matched stimuli in the experimental CLI. Keep missing comparisons unverified. [CLI behavior](project.md#experimental-cli-validation) |
| Next | Improve recognition on the 72 DPI cases that combine low contrast and tilt. Keep the reviewed exports exact and compare the results with independent scans. [Recognition benchmark](project.md#independent-layout-recognition-baseline) |
| Next | Evaluate upload, review and listening on physical devices and with assistive technology. Gather calibrated paired BMC011 captures for hardware validation. [Validation protocol](physical-validation.md) |
| Candidate | Extend shared support for sheet hierarchy, nonlinear components, digital timing, and mixed-signal interfaces as independently verified examples become available. |

## Inputs

| Input | Conversion path | Required evidence |
| --- | --- | --- |
| Netlists in CIR, NET, SP, SPICE, NETLIST, or TXT | Interpret text, units, models, and subcircuits | Topology, parameters, supply, input, and output |
| Markdown | Locate an unambiguous netlist block or linked file | Netlist and available dependencies |
| Vector or text PDF | Preserve native lines, symbols, and text | Junctions, pins, hierarchy, pages, and cross-references |
| Scanned PDF, PNG, JPEG, or static GIF | Correct orientation and reconstruct the netlist from labels, symbols, and wires | Values and connections consistent with the schematic |
| Schematic or board photo | Account for perspective and glare. Compare board sides with the pinout and parts list | Trace continuity, vias, orientation, and pinout. Internal layers and firmware need supporting evidence. |

These inputs describe the roadmap. Current format and topology coverage is recorded separately. [Project record](project.md) · [Image and text intake](https://github.com/mdmarinato/circuit2dsp/pull/31)

## From input to code

1. Identify the content and relevant pages. Prefer native text and geometry and preserve provenance for each observation.
2. Build a graph with components, pins, nodes, values, units, and supporting evidence. Distinguish crossings from junctions, check supplies, and flag ambiguous values. Add OCR passes when measurement shows a benefit.
3. Validate the graph against pinouts and electrical rules. Block automatic export for material open pins, inconsistent connections, or missing models. Locate uncertainties in the input. Treat external schematic readers as sources of proposals and require source evidence for each accepted pin, value, and suffix.
4. Simulate the reviewed circuit in ngspice and compare compiled Vult against it. Check DC operating points, small-signal response, and transient behavior where relevant. Record device models and approximations so agreement with SPICE can be scoped to the reference circuit and conditions. For digital circuits, check levels, vectors, state, reset, clock, timing, and firmware where applicable. Verify hybrid blocks and their interactions.
5. Render with the same stimulus, amplitude, frequency, settings, supply, initial state, load, and sample rate as the reference. Measure each output separately and disclose DC removal or listening gain.

## Criteria for a 1:1 claim

| Layer | Acceptance criterion |
| --- | --- |
| Circuit | Match components, values, polarity, and the pin-level graph, including supply, controls, and outputs. Equivalent node names are acceptable. |
| Code | Compile and run Vult with reproducible stimuli, nominal settings, extremes, and input/output conditioning. |
| Behavior | Compare against independent simulation and a physical capture when available. Measure relevant amplitude, offset, frequency, transients, and spectra. Digital state transitions must match within a defined timing window. |
| Audio | Compare captures with known stimulus and settings. State the error, alignment, and predeclared tolerance for each output. Compare distributions and spectra for noisy or stochastic parts. Demos with unknown settings can support a listening comparison. |
| Automation | Run representative files from upload through audio and code generation. Report correct results, errors, and abstentions with denominators. |

Publish examples with provenance, netlist, Vult, stimulus, and measured results. Identify handwritten reference models and converter-supported circuits.

## Source catalog and recognition

- Select references from the catalog and other sources by the capability each design can exercise. Preserve official identity and category, technical classification, revision, dependencies, and file rights. [Source catalog](../database/README.md)
- Review each module's schematic and pinout, save a reference netlist, and prepare test cases. Distinguish consultation rights from redistribution and training rights. Record photos or examples with known conditions when available. Generated stimuli support conversion and testing without reference audio.
- Measure 96 and 72 DPI degradation with tilt, noise, and compression. Add independent layouts and physical photos. Separate development and evaluation by circuit family before degrading the inputs. Track symbols, fields, pins, wires, and review corrections. Keep user uploads out of training by default.
- Preserve the controlled scan benchmark and publish separate results for full modules and independent layouts. [Degraded scan benchmark](project.md#degraded-scan-benchmark) · [Independent-layout benchmark](project.md#independent-layout-recognition-baseline)
- **BMC011 reference:** the Wave Animator supports compatible color signal-page scans of the audited revision. Physical validation requires a paired capture. [Module README](../database/circuits/bmc011/README.md) · [Record](../database/circuits/bmc011/record.json)

## Integrated Studio direction

Put the provenance and scope of evidence beside results that users can **listen to, inspect, and download**. Start with a working example and show supporting detail as needed. Freeforge continues to provide hosting and routing. Use RC for extraction and transfer-function checks, Falstad for an independent oscillator comparison, and the Monotron branch for a scoped pin-level audit.

### Conversion, verification, and interface contract

| Object | Source | Interface claim |
| --- | --- | --- |
| Circuit | Component graph with values, pins, nodes, and origins. A reviewed netlist can enter the same path. | Recognized circuit or branch, uncertain values, and where conversion stopped. |
| Conversion result | Service classifies file and returns a circuit, known module, review evidence, or blocking reason. | Available listening, review, and export actions. Identify the listening probe and output node. |
| Evidence | Test or report with scope, conditions, versions, and hashes. | Separate **Extraction**, **Model**, and **Hardware** results. Scope claims to the tested model, branch, or device. |
| Circuit record | The existing `record.json` stores identity, revision, and evidence paths. | Provenance, findings, links, and downloads. An ad hoc draft may be downloadable. Catalog entries are maintained in the repository. |
| Comparison | Signal pair with documented origin, output, rate, gain, alignment, and conditions. | Metrics the pairing supports and how to interpret them. |

Use the existing Barton record for the Studio panel. Derive a shared view for Falstad or Monotron when needed. Introduce a schema when real consumers and data justify the contract.

### Work sequence

| Delivery | Acceptance |
| --- | --- |
| Audit upload and review, and measure the RC reference | Reproducible UI findings and environment. Repeatable report with a control that detects a model change. |
| Improve upload feedback and establish an independent recognition suite | Clear actions and outcomes for valid RC, BMC011, scan review, open pins, unsupported files, limits, network errors, and cancelation. Reference truth, negative controls, and family-level partitioning for the suite. |
| Show evidence and the circuit record in Studio | The BMC011 panel links claims to tests or sources. Evidence axes correspond to the catalog. Existing access paths work. |
| Add audio comparison | Check active pairs, synchronized playback, level matching and difference audio. Apply measurements according to comparability when matched catalog audio becomes available. |
| Expand electrical and recognition coverage | Add a circuit reference, controls, and a report per capability. Address the measured blockers before generalizing. |

Run `make verify` and use `CIRCUIT_PREFIX=1` for public-path Studio checks. Record GitHub Actions results when a PR exists. Current measurements and hardware requirements live in the [project record](project.md) and [physical validation protocol](physical-validation.md).

### Interface and accessibility

Audit **file selection → outcome → review → listening and export**. Exercise 320 px reflow, mobile, tablet and desktop dimensions, keyboard, focus, zoom, contrast, and reduced motion. Record evidence from emulation, axe, devices, and assistive technology separately. Use relevant WCAG 2.2 AA criteria, including touch targets and alternatives to pointer-only actions.

Reuse the existing page, panels, and solver. Upload feedback identifies the file, current result, and next action. Distinguish a recognized circuit, known module, review, unsupported topology, and service error. Show indeterminate progress until the API provides real stages. Cancel aborts the browser request and ignores stale responses. Make review fields and routes accessible, and explain export blockers. Preserve static mode, hosted prefix, listening, Workbench, and export.

The visual direction is a bench instrument with meaningful color and text, with glow for signal or focus. Keep the active file, result, and next action available at narrow widths. Base catalog grouping, theming, and localization work on observed problems.

### Electrical reports and recognition benchmarks

Start with **10 kΩ and 100 nF RC low-pass and high-pass at 48 kHz**. The exporter uses the bilinear transform with `k = 2·fs·R·C`. Measure continuous analytical versus ngspice at identical physical frequency, discrete analytical versus compiled Vult, and digital versus continuous at identical nominal frequency. Declare the mapped frequency axis separately and check the response tail before truncating the impulse.

Save gain, phase, references, hashes, versions, rate, and methods in JSON. Set tolerances after measurement. A model-only resistance change should produce a measurable difference. Check determinism within an environment and use numerical tolerances across environments. Additional formats, component values, and a 96 kHz report are extensions. The emitter currently uses 48 kHz.

Preserve the 33-case controlled scan regression. Use independently drawn layouts and verified netlists, and record licenses, provenance, and hashes. Track false acceptance, correct blocking, complete exports, correct, incorrect, and unresolved fields, routes, and human corrections. Publish denominators and uncertainty. Evaluate physical scans separately and base capture guidance on measurements.

### Audio comparison and extensions

- For paired trials, use the same stimulus, settings, and output. Record capture and synchronization. Enable waveform metrics where alignment and reference data support them. Report electrical amplitudes in calibrated units and treat listening gain separately.
- For different stimuli, use listening and per-signal descriptions. Add aggregate metrics when justified by the comparison. Use demos with unknown conditions for listening. Keep user files in the browser and preserve Tab navigation.
- **Physical BMC011:** requires a unit, calibrated interface, and paired capture. Demos and generated audio remain available while the Hardware result is pending.
- A complete circuit can exercise block composition once each block has a reviewed netlist and a verified model. The Monotron R71/C21/R73 audit is an example of validating an isolated branch.
- A circuit with history-dependent elements can exercise calibration from measured data. An LA-2A T4 cell is one possible example. Use calibrated input/output captures with stepped levels and tone bursts to estimate parameters, then validate on separate stimuli.
- Add advanced spectrum views, and ABX when a tested workflow calls for them.
