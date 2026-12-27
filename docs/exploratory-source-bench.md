# Scout queue: new evidence for modeling and emulation

These three sources add independent bench ideas without changing the eight
registered crawler inputs, the shipped Studio library or the BMC011 work.
The [scout records](../database/exploratory-schematic-cases.json) carry pinned
source paths, known hashes, rights boundaries, a positive probe and a
deliberate falsifier per case.

```sh
python scripts/check_schematic_test_cases.py --exploratory
python scripts/check_schematic_test_cases.py --exploratory --source circuit-codex --json
```

| Priority | Candidate | Add to the bench | Pass and fail controls |
| --- | --- | --- | --- |
| 1 | Circuit Codex 5F1 | [DC operating point reproduced](#5f1-dc-operating-point). | Next: obtain a separately supported signal-domain reference. DC agreement is not a playable plugin or a hardware measurement. |
| 2 | Windfisch analog VCO | [Two physical CV sweeps characterized on withheld rows](#windfisch-vco-measurement-only). | Reconcile board, transistors and load before comparing a model. Reversing CV was rejected in both sweeps. Do not silently substitute a vendor model. |
| 3 | Mutable Instruments Plaits | Firmware and DSP core with an upstream host test path. | Use a fixed seed, reset and selected mode for an isolated trigger; compare OUT and AUX separately. An omitted trigger or swapped outputs must fail. This is a firmware-model route, not synthesis of missing firmware or analog board validation. |

The Plaits entry remains a hypothesis. No generated Circuit2DSP model, copied
source files, audio or new hardware measurements were added in this lane. Track the
circuit, model, firmware and test-runner permissions separately.

## 5F1 DC operating point

Run `python scripts/check_codex_5f1_dc.py /path/to/pinned/circuit-codex` with
the [pinned external repository](https://github.com/TheAnalogMaker/circuit-codex/tree/5e969bc8434f8be733b37777bc94b46784618f52)
and `libngspice.so.0` available. The script reads four byte-pinned assets only;
it does not download or run arbitrary netlists. It resolves the two pinned
tube models in memory before starting ngspice.

[Recorded result](evidence/codex-5f1-dc-2026-12-23.json): ngspice 44.2,
27 °C, B+1 imposed at 340 V (not a pass criterion). All seven downstream points
passed the [Circuit Codex chart gates](https://github.com/TheAnalogMaker/circuit-codex/blob/5e969bc8434f8be733b37777bc94b46784618f52/amps/5f1/voltages.yaml):
±5% at the two supply nodes (the project's stricter gate), ±20% at the tube
pins. The published Fender K-EE drawing was cross-checked against the
transcription; it is not a fresh measurement. In the simulation-only R11
negative, B+3 fell from 252.12 V to 110.71 V and five points failed. Removing
the 6V6GT definition was rejected before simulation. The nominal replay
returned identical voltages in the recorded environment.

The upstream fixture assumes a fixed supply; it omits output-transformer
primary resistance, rectifier/supply sag and parts of the signal network.
This corroborates the modeled DC bias only. A separate AC/transient source
with documented input, load, gain, roll-off and overload is needed before
proposing a signal model or a playable proof.

### 5F1-family signal references are not interchangeable

| Reference | What it can establish | Why it is not the factory 5F1 signal gate |
| --- | --- | --- |
| [B.B. Audio's measured DIY build](https://note.com/bluesman1959/n/n126ba5de4c4f?hl=en) | Independent hardware observations for one modified unit: Input 1, 8 Ω resistive load, volume wiper at 49 kΩ to ground, sweep at 20 mV peak and a separate 400/600 mV clipping check. The positive side flattened first at overload. | The unit has no negative feedback, adds a 0.1 µF cathode bypass, and uses a 5AR4 rectifier and a Tango M-757 output transformer. The article's simulation agreement is not a general tolerance, and the published examples do not supply a verified raw sweep and transient dataset. |
| [Vintamped Tweed 1x8 at the pinned revision](https://github.com/MarkusWoeckener/Vintamped/blob/b34fb41262d70ff51b3984500b1822bdb0357a27/docs/tweed-1x8-reference.md) | Separate numerical comparator, with 19 upstream checks passing twice. In its 400 Hz checks H2 was −38.8 dB and H3 −46.9 dB relative to the fundamental; Input 2 was 6.38 dB below Input 1. | Its fitted 360 V supply, replacement transformer, modeled speaker and model parameters are not the 340 V Circuit Codex DC fixture or a measured factory unit. No Circuit2DSP signal implementation was tested against it. |

The [numeric record](evidence/vintamped-5f1-signal-2026-12-23.json) is an
unmodified, standalone run of the upstream GPLv3 test at the pinned revision.
In a separate checkout with the pinned source available, the Linux x86-64
reference command was:

```sh
g++ -std=c++20 -Wall -Wextra -O3 -fno-fast-math -mavx2 -mfma -ffp-contract=off \
  -Isrc -Isrc/dsp tests/test_tweed_1x8.cpp -o /tmp/tweed_1x8_tests
/tmp/tweed_1x8_tests
```

No upstream binary, code, audio or measurement image is shipped here. Keep
the measured variant, external simulation and Circuit Codex DC evidence
separate. None of them qualifies a playable POC-02 for the factory unit.

## Windfisch VCO: measurement only

Read the [pinned experiment](https://github.com/Windfisch/analog-synth/blob/c305a21f717dfa2cc809e3488e7512d5c711304a/measure_vco/experiments/20190625_1v_per_oct_response/README.md)
and [legacy acquisition format](https://github.com/Windfisch/analog-synth/blob/c305a21f717dfa2cc809e3488e7512d5c711304a/measure_vco/README.md).
`python scripts/check_windfisch_cv.py /path/to/experiment` verifies the hashes,
converts legacy period counts to Hz and fits log-frequency against nominal DAC
voltage. It uses the first 512 rows of each sweep in recorded order for fitting
and leaves the remainder out of the fit. These are two transistor variants, not
independent replicates of a single build. Their supply was a nominal 9 V battery,
not a calibrated CV source or logged battery voltage. Do not apply the newer
five-period acquisition format to these files.

| Variant | Withheld rows | Octaves per volt on withheld rows | Prediction RMSE |
| --- | ---: | ---: | ---: |
| BCM847 | 523 | 1.005729 | 12.21 cents |
| Hand-matched BC547B | 520 | 1.003795 | 9.99 cents |

The fitted line was never readjusted to compute these withheld errors. Both
polarity-inverted controls fail the signed-slope gate. A separately inspected
damaged source (`pair3`) fails the parser rather than having its malformed rows
silently dropped. See the [numeric record](evidence/windfisch-vco-cv-2026-12-23.json).
This is a useful baseline for tuning, not a held-out validation of a circuit
solver, a measurement of a second board or proof of physical equivalence.
