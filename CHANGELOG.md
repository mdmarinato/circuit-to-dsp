# Circuit2DSP changelog

[Studio](https://circuit2dsp.mdmarinato.dpdns.org/) · [Install and verify](docs/install.md) · [Roadmap](docs/roadmap.md)

## Unreleased

- [Group related layouts](docs/recognition.md#layout-groups) before evaluation. Recognize voltage suffixes touching a digit and withhold readings that conflict with source marks.
- Show separate JFET terminals and 16 PT2399 pins on the reviewed Korg page. Model the [loaded F3 source follower](docs/references.md#mixer-and-transistor-filter), the feedback wiper and the two clock-dependent losses.

- Index [public handwriting sources](docs/recognition.md#public-handwriting-collection) locally with pinned hashes, original links and separate development and reserved files.
- Read tilted and high-contrast handwriting, check decimal and unit evidence, suggest AC ports and leave ambiguous crossing pins unresolved. [Recognition](docs/recognition.md#hand-drawn-schematics)
- Bind 50 schematic values in the [Monotron model](docs/references.md#monotron-scope). Separate the VCO and line paths, solve Q12 and Q13 together and model both PT2399 filters, tap smoothing and the return network. Expose 15 probes with compiled stability checks.

- Compare gain and phase on all internal wires in [AC review](docs/recognition.md#in-studio). An inconsistent probe blocks export even if the selected output agrees.
- [Review an AC network in Studio](docs/recognition.md#in-studio). Confirm the wiring and values, then download the checked Vult model and measurement report.
- Recover source and resistor connections in [projected photographs](docs/recognition.md#perspective-comparison). Reviewed DC checks improved from 38 to 48 of 48 views.
- Suggest [handwritten values and source directions](docs/recognition.md#hand-drawn-schematics) for review in Studio. All 24 original and 36 additional DC rotations pass with reviewed inputs.
- [Validate passive AC drawings](docs/recognition.md#review-an-ac-network) locally. Export Vult after the nodal solution and compiled response agree with ngspice.
- Correct C44 to 330 µF. Compare [Monotron output stages](docs/references.md#monotron-scope) before and after coupling into assumed resistive loads.
- [Trace pen strokes](docs/recognition.md#hand-drawn-schematics) on unevenly lit paper, including diagonal wires and irregular components. Show wire identifiers at both terminals of a selected part.
- [Reconstruct reviewed DC circuits](docs/recognition.md#review-a-dc-network) locally and check six external drawings against ngspice.
- [Inspect uploaded schematics](docs/recognition.md#inspect-a-schematic) page by page. Search component candidates, inspect provisional wire groups and download the evidence as JSON.
- [Detect circuits and wires](docs/recognition.md) in selected RC, two-stage RC and series RLC scans. Inspect proposed ports and labels before export.
- Read passive CircuitJS text drawings and compare three upstream examples with independently specified netlists. Track abstentions across five [external image sets](docs/recognition.md#external-drawings).
- Play [Monotron Delay](docs/references.md#korg-monotron-delay) in Studio and switch to the isolated branch for electrical checks. Studio, the CLI and the standalone player share the instrument model.
- Open [CGS26 Analog Logic](docs/references.md#cgs26-analog-logic) from the library, the published board photo or the logic schematic. The model covers four ideal outputs.

## 0.4.1 · 2026-12-15

- Recognize [light lines on dark image backgrounds](docs/scans.md#dark-background-images) during scan review.
- Reduce [input aliasing](docs/validation.md#studio-input-aliasing) for sawtooth and square waves. Regenerate paired test recordings for these inputs.
- Fixed public potentiometer exports in [Freeforge #23](https://github.com/mdmarinato/freeforge/pull/23). The Worker now forwards the selected resistance to both endpoints.
- Added a [public export check](docs/deployment.md#check-a-public-deployment) for both Studio addresses. It verifies the selected potentiometer value in the generated Vult source.
- Clarified the difference between the Studio library and the legacy audio catalog. Added OCR tool credits and checks for absolute guide links in release notes.

[Release notes](downloads/v0.4.1/README.md) · [Checksums](downloads/v0.4.1/SHA256SUMS.txt) · [Downloads](https://github.com/mdmarinato/circuit2dsp/releases/tag/v0.4.1)

## 0.4.0 · 2026-12-15

- Added live controls and probe exports for BMC011 and Falstad, plus a shortcut to the Monotron emulator.
- Made the original source available alongside each of the 14 library entries.
- Improved low-resolution label recognition and faded JPEG review. Open wires still block export.
- Added passive graph analysis, diode models, a matched NPN drive example and calibrated WAV comparisons. Physical validation remains open.

[Release and downloads](https://github.com/mdmarinato/circuit2dsp/releases/tag/v0.4.0) · [Checksums](downloads/v0.4.0/SHA256SUMS.txt) · [Validation limits](docs/validation.md)

## 0.3.2 · 2026-12-15

- Brought 11 circuits into Studio with switched RC loads, capacitor choices and an adjustable ladder.
- Added Inspector evidence and comparisons for the selected model.

[Release and downloads](https://github.com/mdmarinato/circuit2dsp/releases/tag/v0.3.2) · [Checksums](downloads/v0.3.2/SHA256SUMS.txt)

## Earlier source tags · 2026-12-08

| Version | Changes |
| --- | --- |
| [0.3.1](https://github.com/mdmarinato/circuit2dsp/tree/v0.3.1) | Improved OCR on low-resolution scans. |
| [0.3.0](https://github.com/mdmarinato/circuit2dsp/tree/v0.3.0) | Unified Studio workflows, supported hosting under a URL prefix and improved degraded scan review. |
| [0.2.0](https://github.com/mdmarinato/circuit2dsp/tree/v0.2.0) | Improved scanned RC recognition and consolidated the project record. |
| [0.1.0](https://github.com/mdmarinato/circuit2dsp/tree/v0.1.0) | Packaged the schematic and netlist converter, browser audition and Vult export. |
