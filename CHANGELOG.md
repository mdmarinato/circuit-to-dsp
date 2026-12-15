# Circuit2DSP changelog

[Studio](https://circuit2dsp.mdmarinato.dpdns.org/) · [Install and verify](docs/install.md) · [Roadmap](docs/roadmap.md)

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
