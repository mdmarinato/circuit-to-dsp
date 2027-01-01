# Circuit2DSP changelog

[Studio](https://circuit2dsp.mdmarinato.dpdns.org/) · [Install and verify](docs/install.md) · [Roadmap](docs/roadmap.md)

## 0.11.0

- Explore the [source catalog](web/source-catalog.html) and focused numerical
  reference pages. Keep Mic/AUX opt-in and retain the Studio examples.
- Preserve source provenance across 90 registered cases. Keep the
  [parallel DAC](docs/evidence/bmc077-parallel-dac.md) and
  [common-input gates](docs/evidence/bmc076-common-input.md) blocked.
  Record failed calibration, precision, timing and connectivity checks
  alongside successful conditional comparisons.
- Extend standalone and hosted review, generated JavaScript and native
  comparisons, plugin diagnostics and the local deployment preflight.
  Update the optional PDF review dependency to PyMuPDF 1.26.7.

- Add bounded opt-in MNA cross-audits, explicit series-RLC candidate
  and Sallen-Key precision correction profiles, with independent
  references, verified bundle identities and fail-closed publication.
  Ordinary output selection and existing qualification bounds remain intact.
- Expand time-domain, native/JS precision and graph conservation evidence
  with separate references, full-sample witnesses and explicit refused cases.
- Protect KiCad and SPICE/Markdown intake against dropped pin identities,
  model overrides, dependencies, conditional/hierarchical records, implicit
  options and initial states; keep standalone preview aligned with hosted guards.
- Add an authored browser refusal/recovery check to the Studio CI runner.

See the [consolidation and next qualification gates](docs/evidence/consolidation-2026-12-30.md)
for earlier evidence and the [release notes](downloads/v0.11.0/README.md) for download links and limits.

## 0.10.1

- Compare a reviewed parts list with library models. Import CSV or text, read printed lists, and review individual component photos before counting them. See the [Parts planner](docs/stock.md) for limitations and private evaluation.
- Read leading and trailing resistor decimal markers and skip incompatible captions when inspecting nearby parts.
- Harden KiCad XML parsing and bound input scanning for timer and leveler uploads. Refresh Python dependencies with `python -m pip install -r requirements.txt` before running Studio from source. Published 0.10.0 downloads predate these changes.

## 0.10.0

- Isolate ngspice output settings across compressor and oscillator probes.
- Document historical CA-72 pitch tracking and the remaining timing-current discrepancy. See the [release notes](downloads/v0.10.0/README.md).

- Group the existing Studio library into an accessible, responsive circuit atlas without adding a second catalog or a new loading path.

- Qualify original Studio synth, dynamics and active-filter workflows with pinned Linux plugin hosts.
- Extend native KiCad and bounded SPICE intake, with explicit port and load assumptions and inspection-only diagnostics when evidence is incomplete.
- Keep the active circuit safe during unsuccessful uploads, A/B playback recovery and unverified offline feedback imports.
- Add a fixed loaded-divider builder and replayable checks for candidate artifacts.

See the [consolidated preview status](docs/preview-status.md) for exact
revisions, local-package boundaries and remaining verification.


## 0.10.0-rc.4 · Release candidate

- Keep the active circuit when a legacy KiCad read is canceled. Warn when a declared child sheet has no exported components.
- Inspect LTspice drawings as metadata without treating them as verified wiring.
- Refuse unresolved SPICE model files, subcircuits, and explicit initial conditions in flat import rather than silently dropping them.
- Report normalized fit residuals for loaded-RC bench captures without claiming calibration.

See the [candidate notes](downloads/v0.10.0-rc.4/README.md).

## 0.10.0-rc.3 · 2026-12-24

- Preserve the active Studio circuit when an import is refused, and group examples in the circuit atlas.
- Support the explicitly bounded inverting resistive T-feedback network and keep unsupported feedback inspection-only.
- Add locally reproducible loaded-RC bench tooling, independent PDF field checks, and a VST3 teardown probe.

See the [preview notes](downloads/v0.10.0-rc.3/README.md) and
[local test index](docs/evidence/local-integration-2026-12-24.md).

## 0.10.0-rc.2 · 2026-12-23

- Install KiCad 10 for native schematic verification on GitHub Actions.
- Add a topology-only KiCad pilot for a supported two-jack passive attenuator.

See the [preview notes](downloads/v0.10.0-rc.2/README.md).

## 0.10.0-rc.1 · 2026-12-23

- Audition and export supported oscillator, compressor, diode-drive and leveler profiles from the circuit factory.
- Build a Schmitt MIDI CLAP or a native leveler effect from the verified circuit downloaded in Studio.
- Expand native KiCad import and signed raster inspection without treating visual candidates as verified connections.
- Preserve generated audio and its source when a replacement upload does not complete.

See the [preview notes](downloads/v0.10.0-rc.1/README.md).

## 0.9.1 · 2026-12-23

- Export the selected BMC011 listening probe as Vult. LFO A/B/C and IN have distinct compiler-compatible filenames; the default OUT export is unchanged.

- Keep prepared Test history A/B comparisons and downloaded evidence intact while changing the live probe, waveform or pitch.

## 0.9.0 · 2026-12-22

- Check [coupled diode networks](docs/solver-study.md#offline-coupled-solver) offline against ngspice at every internal node and OUT, including DC, bursts and ramps.
- Jump to Audit, read contextual guides and follow component symbols in Studio. Route local audio through [Monotron AUX](docs/references.md#standalone-monotron-player) with separate monitoring and responsive knob labels.
- [Preflight a VPS update](docs/deployment.md#update-an-existing-vps) before switching revisions and verify public routes separately.
- Compare [numbered KiCad pins](docs/kicad-audit.md) and check [Studio catalog coverage](docs/build.md#verify-and-rebuild) by conversion path.
- Export [C++ wave digital filters](docs/engine-study.md) for supported passive networks. Verify the oversampled path at 48 kHz and compare [symbolic transfer functions](docs/symbolic.md).
- Reuse the solved output voltage in linear Vult state updates.
- Separate microphone capture and monitoring, freeze aligned traces and inspect peak levels in [Play music](docs/controls.md#play-music).
- Verify [input and interstage capacitors in two-shunt diode ladders](docs/validation.md#reactive-diode-comparison) against ngspice before CLI export.

See the [roadmap](docs/roadmap.md#status-and-next-work) for pending verification and coverage.

## 0.8.0 · 2026-12-19

- [Compare two circuits](docs/controls.md#play-music) without restarting the groove or the recording. A follows the selected probe and B plays a second circuit at its default settings. Isolate the bass or drums and choose how to route the kit.
- Fix playback and recording for locally opened Studio pages when the browser supplies no audio input buffer.
- Check additional handwritten units and PT2399 pin connections. Exercise Linux CLAP editor startup and state recall.
- Check KiCad diode symbols, explicit junction models and anode/cathode assignments before comparing compiled Vult with ngspice.
- [Read a KiCad schematic or XML netlist](docs/build.md#native-kicad-input-and-reference-checks) directly or compare it with an independently traced PDF or scan.
- [Convert a schematic or netlist](docs/build.md#automatic-conversion) and save the measured Vult export, netlist and pin evidence together. Explicit SPICE simulation failures now exit nonzero.
- Studio explains where imported circuits are processed. The Python service asks browsers and proxies to avoid caching conversion results and upload errors.
- Standalone PDF import now verifies the PDF.js reader and worker before opening a document. Text netlists still work offline.
- The [guides](docs/README.md) link to release checksums, private local setup and the corrected ngspice license.

## 0.7.0 · 2026-12-16

- [Play music](docs/controls.md#play-music) adds bass, plucks, synchronized drums, original/circuit switching and two effect slots. Switch filters during a take. Use stereo, MIDI controllers, local mix presets and 44.1, 48 or 96 kHz WAV output.
- [Correct a drawing](docs/recognition.md#edit-a-drawing) and check the reviewed netlist against compiled Vult. Read small reference/value pairs, additional handwritten units and printed terminal marks.
- Export ideal negative-feedback networks and red LED models. Explore [21 Monotron probes](docs/references.md#monotron-scope) and 65 schematic values, including oscillator integration, rail drop and delay bandwidth estimates.
- Build [stereo plugins with an editor](docs/plugins.md#stereo-and-editor). Keep hardware comparisons paused.

## 0.6.0 · 2026-12-16

- [Play music](docs/controls.md#play-music) through a supported circuit, record mono WAV and open a validated AC circuit for audition. Use a local file, microphone, line input, computer keyboard or Web MIDI.
- [Build native Linux plugins](docs/plugins.md) from trusted local Vult exports. CI runs VST3, CLAP and LADSPA audio checks.
- [Read schematics](docs/recognition.md#vector-contact-checks) with split wire crossings, inclined resistors, rectangular ICs and repeated CircuitJS ground symbols. Suggest more explicit handwritten units and check a single thin bridge between digits.
- [Model diode networks](docs/validation.md#diode-networks) with external capacitors or a generic germanium junction. Adjust temperature and tail current on the matched NPN pair. Apply 2× oversampling in music mode for the NPN drive and resistive diode networks.
- [Trace and play the Monotron](docs/references.md#monotron-scope) with 58 schematic values and 17 probes. Inspect the estimated Q11 bias shift and D1/D2 feedback clamp. Full chip and hardware behavior remain unverified.

- Identify the deployment checker on public requests, report failed endpoints and check both hosts after an HTTP error. [Verify an existing 0.5.0 deployment](docs/deployment.md#verify-050-without-restarting) without restarting the service.

## 0.5.0 · 2026-12-15

- [Inspect a schematic](docs/recognition.md#inspect-a-schematic) by page. Search references, check terminals and download wire groups. Detect selected RC, two-stage RC and series RLC filters in scans.
- [Read handwriting](docs/recognition.md#hand-drawn-schematics) under uneven light, tilt and perspective. Suggest values and source directions, separate a touching V suffix and keep ambiguous wires and unit conflicts under review.
- [Group related drawings](docs/recognition.md#layout-groups) from public source annotations before evaluation. The index keeps 812 images outside development.
- Reconstruct reviewed DC networks and [export passive AC models](docs/recognition.md#in-studio) through Studio or the CLI. Check every internal wire against ngspice. Keep inconsistent or disconnected reviews blocked.
- [Play Monotron Delay](docs/references.md#monotron-scope) in Studio or the standalone player. Bind 50 schematic values and expose 15 probes. Trace F1–F3 and the 16 PT2399 pins on the reviewed Korg PDF. Solve Q12, Q13, the loaded F3 follower and the delay filters and return. Correct C44 to 330 µF.
- Read passive CircuitJS text drawings. Open [CGS26 Analog Logic](docs/references.md#cgs26-analog-logic) from the library, board photo or schematic.
- Preserve reviewed AC uploads through the public proxy. [Check deployment](docs/deployment.md#runtime-dependencies) with the verified Monotron reference and a 0.5 V divider.

[Release notes](downloads/v0.5.0/README.md) · [Checksums](downloads/v0.5.0/SHA256SUMS.txt) · [Source](https://github.com/mdmarinato/circuit2dsp/tree/v0.5.0)

## 0.4.1 · 2026-12-15

- Recognize [light lines on dark image backgrounds](docs/scans.md#dark-background-images) during scan review.
- Reduce [input aliasing](docs/validation.md#studio-input-aliasing) for sawtooth and square waves. Regenerate paired test recordings for these inputs.
- Fixed public potentiometer exports in [Freeforge #23](https://github.com/mdmarinato/freeforge/pull/23). The Worker now forwards the selected resistance to both endpoints.
- Added a [public export check](docs/deployment.md#check-a-public-deployment) for both Studio addresses. It verifies the selected potentiometer value in the generated Vult source.
- Clarified the difference between the Studio library and the legacy audio catalog. Added OCR tool credits and checks for absolute guide links in release notes.

[Release notes](downloads/v0.4.1/README.md) · [Checksums](downloads/v0.4.1/SHA256SUMS.txt) · [Source](https://github.com/mdmarinato/circuit2dsp/tree/v0.4.1)

## 0.4.0 · 2026-12-15

- Added live controls and probe exports for BMC011 and Falstad, plus a shortcut to the Monotron emulator.
- Made the original source available alongside each of the 14 library entries.
- Improved low-resolution label recognition and faded JPEG review. Open wires still block export.
- Added passive graph analysis, diode models, a matched NPN drive example and calibrated WAV comparisons. Physical validation remains open.

[Source](https://github.com/mdmarinato/circuit2dsp/tree/v0.4.0) · [Checksums](downloads/v0.4.0/SHA256SUMS.txt) · [Validation limits](docs/validation.md)

## 0.3.2 · 2026-12-15

- Brought 11 circuits into Studio with switched RC loads, capacitor choices and an adjustable ladder.
- Added Inspector evidence and comparisons for the selected model.

[Source at v0.3.2](https://github.com/mdmarinato/circuit2dsp/tree/v0.3.2) · [Checksums](downloads/v0.3.2/SHA256SUMS.txt)

## Earlier source tags · 2026-12-08

| Version | Changes |
| --- | --- |
| [0.3.1](https://github.com/mdmarinato/circuit2dsp/tree/v0.3.1) | Improved OCR on low-resolution scans. |
| [0.3.0](https://github.com/mdmarinato/circuit2dsp/tree/v0.3.0) | Unified Studio workflows, supported hosting under a URL prefix and improved degraded scan review. |
| [0.2.0](https://github.com/mdmarinato/circuit2dsp/tree/v0.2.0) | Improved scanned RC recognition and consolidated the project record. |
| [0.1.0](https://github.com/mdmarinato/circuit2dsp/tree/v0.1.0) | Packaged the schematic and netlist converter, browser audition and Vult export. |
