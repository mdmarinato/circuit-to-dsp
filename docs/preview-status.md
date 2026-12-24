# Circuit factory preview: consolidated status

**Audit date:** 2026-12-23 (America/Sao_Paulo). This document describes
development work, not a release or deployment. The audited code is
[`749b6d3`](https://github.com/mdmarinato/circuit-to-dsp/commit/749b6d362fc52e5d5360a14e721dac94379a2133).

## What is on GitHub

| Track | Verified revision and scope |
| --- | --- |
| Stable | [v0.9.1](https://github.com/mdmarinato/circuit-to-dsp/releases/tag/v0.9.1) is Latest; its tag and `main` point to `53fb9d4`. |
| Published prerelease | [v0.10.0-rc.2](https://github.com/mdmarinato/circuit-to-dsp/releases/tag/v0.10.0-rc.2) is a prerelease at `3d7fd51`; it does not include later preview work. |
| Functional preview | The branch `preview/circuit-factory` includes all functional RC4 changes plus the later KiCad placeholder diagnostic. The audited head is 78 commits ahead of stable; across seven historical branches, all nine branch-only patches were equivalent to patches already in the preview. There were no open pull requests. Historical branches were not deleted or merged again. |
| RC3 and RC4 | These were separately delivered local source candidates, not GitHub tags, public downloads, or deployments. The local RC4 source tree `19ba6e97eddfcd3057ed9f9b203c291cbdb455c2` has the same functional content as preview checkpoint `adcb91c`, plus local candidate identity and notes. The later diagnostic `749b6d3` is on the branch, not inside the delivered RC4 ZIP. |

The RC4 source ZIP SHA-256 is
`4318697a5dfd2dec8120228b0a2ded8cfa5ae430c26d1eb490df524362841a22`.
The delivery ZIP containing it and separate instructions has SHA-256
`3d972ca84c10a8c6650cab7e84a98ae8f7bf801b427d84066ce4c76222707cee`.
These are fingerprints of the already-delivered files, not GitHub download
links. GitHub did not report check runs for the two latest functional
checkpoints at audit time; the qualification reported below ran locally.

## What the updates delivered

| Area | Current path and evidence |
| --- | --- |
| Source and pin validation | [KiCad audit](kicad-audit.md), [import guide](import.md) and the [coverage matrix](factory-coverage.md) separate exact native pin/net data, port confirmation, bounded passive SPICE and review-only drawings. The app distinguishes unsupported DipTrace, legacy KiCad, empty exports, ambiguous pins, physical LM555s and stock passive placeholders. The latest diagnostic groups exact placeholder labels without supplying values or a model. |
| Authored synth and effects | The [three-circuit trial](factory-trial.md) covers a [Schmitt MIDI instrument](factory-schmitt-voice.md), [feed-forward compressor](factory-compressor.md) and [two-reservoir leveler](factory-leveler.md). Separate examples cover a [diode drive](factory-drive.md), an [ideal timer pair](factory-timer-pair.md) and a bounded CircuitJS oscillator. Compiler and host evidence applies to these specific profiles, not arbitrary synthesizers or IC macromodels. |
| Studio workflow | Generated dry/processed A/B retains the playhead; failed playback can retry the same WAV. Local compressor/leveler preview handles PCM16 mono or dual-mono stereo at 44.1/48/96 kHz without resampling. The [fixed-divider builder](factory-loaded-pot.md) previews or downloads without changing the open circuit. Standalone refuses unverified op-amp imports and text edits; the local Python service can verify supported feedback networks. |
| Native handoff and active filters | The [explicit-gain Sallen–Key](factory-sallen-key-gain.md) is an original ideal 1.6 V/V model. Its exact Studio Vult download was tested in Linux CLAP/VST3 at 48 kHz mono, with matching host output and bit-exact bypass at 44.1/96 kHz for this plugin. The unstable variants remain inspection-only in server-backed Studio. The labeled Schmitt worklet remains a loopback experiment, not the shipped keyboard backend. |
| A real native file to plugin | [Len Popp's passive attenuator](factory-real-attenuator.md) reached Vult from the author's schematic without hand-editing the netlist. Eight direction/load/mount combinations agreed with independent ngspice within 3.443e-9 dB. One configuration went through Linux CLAP and VST3. The input direction and load were explicitly declared; neither a physical unit nor generic KiCad support was tested. |
| Qualification and packaging | The local RC4 exact tree passed the required suite (367 cases collected, two optional cases verified separately), 38/38 factory checks with evidence hashes, the strict three-circuit trial, and the standalone guard in Chromium and Firefox. The official ZIP and TAR had 491 regular members each and reproduced byte for byte. The post-RC4 change had nine targeted KiCad HTTP tests and a Chromium check on both routes; it did not trigger another full RC4 build. |

## What is not yet demonstrated

- Camera photos and scanned schematics support review, not automatic
  reconstruction or export. In an earlier paired benchmark, 0 of 16
  original Barton/CGS drawing/photo uploads exported DSP. A
  [later registered corpus](registered-corpus.md) reports its separate
  results; do not combine resized or re-encoded copies as independent cases.
- The [Hawk453 Sallen–Key](https://github.com/Hawk453/Active-Low-Pass-Filter-PCB/tree/b59b4e087318499946eb5b6d5dd51af5d12caab6)
  supplied native connectivity but had six literal R/C placeholders.
  Reporting them together does not establish the component values or the
  LM741 model.
- The [2600ish VCF](https://github.com/mohoyt/2600ish_vcf/tree/3546edf933df33979cc11000c67504eab0c0ef43)
  stayed inspection-only in both routes. A separate manual, explicitly
  idealized projection of its input summer, not the filter, gave −1 V/V
  versus approximately −0.999999997 in ngspice at 20 Hz, 1 kHz and 20 kHz.
  This does not prove real TL074 behavior, LM3900 models, bias and control
  states, component variants, or automatic fragment extraction.
- Measurement agreement in a Linux test host is not certification in a
  commercial DAW, a real speaker or interface test, or hardware parity.
  The [measurement notes](factory-measurement.md) separate simulation,
  processor timing and the unperformed physical bench checks.

## Recommendation

Keep the preview separate from stable until the next gate. First choose one
real active native design with documented values, pins, supply, model, source
and load. Verify a complete, explicitly scoped stage from native input to
compiled output, compare with independent SPICE, then use the same stimulus
on hardware. Log each tier independently: topology read, model exported,
software compared, hardware measured. If the required data is missing,
improve the blocker and leave the project inspection-only rather than
loosening symbol rules or guessing values.
