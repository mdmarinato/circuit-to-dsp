# Circuit2DSP documentation

## Use Studio

[Try the audio controls](install.md#try-the-audio-controls) · [What changed in 0.10.1](../downloads/v0.10.1/README.md)

- [Install and verify](install.md) covers the packaged source, checksums and local setup.
- [Parts planner](stock.md) compares a temporary inventory with circuit requirements in the development checkout.
- [Controls](controls.md) explains the circuit library, listening probe, switches and potentiometer.
- [Playable proofs of concept](proof-of-concepts.md) tracks the Monotron reference and the proposed follow-ons.
- [Play music](controls.md#play-music) explains recording, audio files, line input and MIDI.
- [Build a plugin](plugins.md) takes an exported Vult file into a 48 kHz music session.
- [Import a schematic](import.md) includes sample drawings, netlists and a scan review walkthrough.
- [Input and test matrix](input-matrix.md) maps formats to examples, sources, checks and applications.
- [Measure and compare](validation.md) explains the reference data, listening tests and exported reports.

## Check the evidence

- [Consolidated preview status](preview-status.md) covers synchronized updates, their evidence, and remaining qualification.

- [KiCad pin audit](kicad-audit.md) compares numbered pins and values across two export formats.
- [Symbolic verification](symbolic.md) derives the analog response of nine passive filters and checks compiled Vult.
- [Wave digital filters](engine-study.md) covers C++ export, oversampling, latency and reference measurements.
- [Reader comparison](reader-study.md) tracks transcription limits. [Solver experiments](solver-study.md) cover nonlinear convergence.

- [Reference circuits](references.md) covers the Falstad oscillator, Monotron Delay and CGS26 Analog Logic.
- [Schematic recognition](recognition.md) documents automatic detection, external drawings and review limits.
- [BMC011 Wave Animator](bmc011.md) records the pin audit, scan tests and audio model.
- [Scan benchmarks](scans.md) compares recognition across layouts, resolutions and failure cases.
- [Hardware and accessibility](testing.md) separates automated checks from physical trials.
- [Schematic sources](catalog.md) documents the catalog, reuse terms and file intake results.

## Develop and maintain

- [Build and test](build.md) covers the toolchain, verification reports and experimental CLI.
- [Repository layout](architecture.md) maps the source files to each stage of the converter.
- [Deployment](deployment.md) covers hosting, reverse proxy routing and rollback. Follow the [VPS update procedure](deployment.md#update-an-existing-vps) for an approved revision.
- [Roadmap](roadmap.md) lists delivered features, known limits and planned work.
- [Contributing](../.github/CONTRIBUTING.md) explains how to report issues and prepare changes.
- [Security and privacy](../.github/SECURITY.md) covers uploads and responsible reporting.
- [Licenses and credits](licenses.md) identifies third-party dependencies and their terms.

[Changelog](../CHANGELOG.md) · [Release 0.10.1](../downloads/v0.10.1/README.md) · [Circuit2DSP home](../README.md)
