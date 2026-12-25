# Gate 6: measured-data intake, 2026-12-24

Reviewed the publishers' public descriptions and, for the perfboard RC case,
the published results. This is a source triage record, not a Circuit2DSP
measurement run. No external measurement files or code were added to this
repository, and no new acceptance result was recorded.

| Source | What's useful | Why it doesn't close Gate 6 |
| --- | --- | --- |
| [Giux-Lab perfboard RC experiment](https://giux-lab.it/en/2026/12/08/perfboard-rc-bode-plot-real-measurements-gxtxt/) | The same board was tested with step and sine stimuli. The capacitance was estimated from the step before predicting the sine response. The article links two-channel scope captures and gives the channel connections. | Strong pilot only. Data files and hashes were not verified, redistribution rights were not established, and the published method does not specify probe loading or calibration uncertainty. The article reports a phase discrepancy of about 6° at 200 Hz, where the output occupies five digitizer levels. Do not change the tolerance or drop that row to win a pass. |
| [F540 RC filters lab](https://gwiederhecker.github.io/F540_jbook/guides/exp1/exp1-guide.html#downloadable-dataset-1) | Measured gain/phase tables are linked with board photos and oscilloscope screenshots; separately acquired two-tone traces are also described. | The archives and data permissions were not verified. Screen images are not original waveforms. Confirm as-built component values, loading, and measurement validity against the exact capture before using its rows as an oracle. |
| [Wiener–Hammerstein with process noise, TU Eindhoven](https://research.tue.nl/p/en/datasets/wiener-hammerstein-benchmark-with-process-noise) | Nonlinear electronic bench with separate estimation/test records and documented measurements. | The authors warn that the actual resistors and op-amp type can differ from the indicative schematic. Useful for system-identification experiments, not evidence of fidelity to an unchanged netlist. Do not substitute parameters fitted to the published test records. |
| [GREMAN broadband passive impedance, CC BY 4.0](https://zenodo.org/records/23259842) | Licensed measured impedance for documented passive networks; potentially useful for a separate one-port comparison. | The measured observable is impedance/reflection, not simultaneous input/output voltage at the declared load. It cannot replace a transfer or waveform measurement. The archive was not inspected. |

## Next eligible measurement

Use one unchanged build that matches a supported import route. Before seeing
the holdout, capture its native netlist or reviewed as-built netlist, device
revision and part identities, measured values, wiring, source/return, load
and probe impedance, control settings, instrumentation and uncertainty.
Retain both channels and the raw metadata. Record permissions, source
revision and file hashes. Use setup and calibration data to fix alignment
and any model parameters; keep separate trials sealed for comparison.
Freeze applicable gain, phase, nonlinearity and waveform limits before
testing. Use a wrong-load or wrong-component control to show the comparison
rejects known changes. If the held-out data show distortion or noise outside
the declared model and instrumentation bounds, report the mismatch rather
than reclassifying the measurement.

The [owned loaded-RC protocol](gate6-owned-rc-bench.md) is a separate way to
rehearse this method without relying on reuse terms for the external sweep. It
cannot validate the Gate 5 amplifier, a full nonlinear circuit, or the
factory's measured-fidelity gate. The scope and progress ledger remain
unchanged.

## Exact CSV audit: the published magnitude sweep and report differ

Read the [MIT-licensed RC automation project](https://github.com/OmarAbdeldayem/RF-lab-automation-bode/tree/7123a3b1c894fbf3f27312ba44a09588fb2d8eac)
at the pinned revision. The report describes 30 points from 100 Hz to
100 kHz and input near 2.06 Vpp. The checked-in
[`bode.csv`](https://github.com/OmarAbdeldayem/RF-lab-automation-bode/blob/7123a3b1c894fbf3f27312ba44a09588fb2d8eac/bode.csv)
is 1,951 bytes, Git blob `ef095622bdec6c533d1ae86b323ceca62c79653d`,
SHA-256 `d7d9ec58e8f75254fe749dc072d75b7f6b9387ead8e3a9ecbd8c7f08dd6e0a84`.

A standard-library CSV read of those exact bytes counted 40 rows from 10 Hz
to 100 kHz, an input range of 0.32–2.10 Vpp, and three zero-output rows
without a gain value. The only columns are frequency, input, output, and gain;
there is no phase or raw trace. Reproduce without executing the upstream
instrument-control code:

```sh
sha256sum bode.csv
python - <<'PY'
import csv
with open("bode.csv", newline="") as f:
    rows = list(csv.DictReader(f))
print(len(rows), rows[0]["freq_Hz"], rows[-1]["freq_Hz"])
print(min(float(r["vin"]) for r in rows), max(float(r["vin"]) for r in rows))
print(sum(float(r["vout"]) == 0 and r["gain_dB"] == "" for r in rows))
print(list(rows[0]))
PY
```

The CSV cannot substantiate the report's stated acquisition. It may be from
a different run; the audit does not determine why. Use neither the reported
cutoff nor an edited subset of the CSV to score Gate 6. This check read
numerical data only; it did not run Circuit2DSP on the case.

## F540 two-tone capture: one measured pilot, not an acceptance pass

The [F540 source recording](https://github.com/gwiederhecker/F540_jbook/blob/807bf4fea739b19c90d573e3e3351e986988d64a/guides/exp1/dados/fft_exemplo_experimental_pa_00_34_22.dat)
was retrieved as exact Git blob `77909d9315077954b357009688d55c586f3333c7`.
It contains 2,500 simultaneous voltage pairs with a 10 µs interval, not
an oscilloscope image or a derived sweep table. It is not redistributed.

A joint DC/500 Hz/5 kHz sinusoidal fit preserved the original channel
orientation and acquisition times. Only the 500 Hz magnitude of the
first half set an ideal high-pass time constant (equivalent cutoff
1,123.11 Hz). The 1 kΩ model resistor sets the normalization; neither
it nor the derived capacitance is evidence of the physical component's
value. Compare only to the second temporal half, without fitting it or
using phase in the fit. This is an exploratory split of one acquisition,
not a separately acquired blind trial.

At 5 kHz, ngspice differed from the second-half measurement by
+0.0041 dB and −0.1485°. The compiled Vult high-pass, evaluated at the
literal frequency at 48 kHz, differed by +0.0188 dB and −0.5897°.
Bilinear frequency mapping instead isolates the implementation and
matches ngspice within 0.000000005 dB and 0.00000005° across both tones.
The mapping explains an implementation distinction; it is not a
correction to the measured data or a physical-quality pass. Low-pass
and swapped-channel controls produced large phase errors; the same
analysis detects both.

```sh
python -m scripts.check_f540_two_tone /path/to/fft_exemplo_experimental_pa_00_34_22.dat
```

The raw capture, as-built component values, load/probe impedance,
calibration uncertainty and independently acquired trials are different
requirements. Only the raw capture and its numerical pilot are established
here. Gate 6 remains open.

## Second F540 acquisition: low-pass prediction without retuning

The [publisher's pinned two-tone ZIP](https://github.com/gwiederhecker/F540_jbook/blob/807bf4fea739b19c90d573e3e3351e986988d64a/guides/exp1/dados/two-tones.zip)
contains a separate 2,500-pair low-pass recording. Archive Git blob:
`04c6e57916499a586fb09a8e15e2862f82861f6b`; SHA-256:
`4cd055f459f905ec69e978e9cb128aa37ae33efeb6ad05d46ec8ea0466829738`.
The archive's high-pass recording is byte-identical to the earlier input.
Extract only the exact named data member; no image or external data is
bundled. Low-pass file SHA-256:
`46a01a3e5859858ca9d9c012b393a0e88ea49bd06797dc01685cbf11dc3c48b3`.

Use the already frozen high-pass time constant, exchange the ideal R and C
positions, and compare against all rows of the separate low-pass recording.
Do not choose a low-pass time constant, gain, alignment, or channel order
from the low-pass data. This checks transfer of the model across topologies,
not that the two physical builds share identical parts or instruments.

| Tone | ngspice minus measured magnitude / phase | Compiled Vult at 48 kHz minus measured magnitude / phase |
| --- | --- | --- |
| 500 Hz | +0.105 dB / −0.090° | +0.104 dB / −0.098° |
| 5 kHz | −0.136 dB / +0.025° | −0.439 dB / −0.416° |

At 5 kHz, bilinear frequency mapping removes about 0.303 dB of the
literal-frequency implementation difference, not the remaining discrepancy
with the actual trace. The two halves of the low-pass recording differ by
0.098 dB and 0.808° at 5 kHz; this is observed variation, not a calibration
uncertainty estimate. The wrong high-pass model misses phase by about 90°
at both tones; reversing the measured channels misses phase by about 155°
at 5 kHz. Both are reported rather than silently corrected.

```sh
unzip -p two-tones.zip fft_exemplo_experimental_pb_20_13_54.dat > low-pass.dat
python -m scripts.check_f540_two_tone high-pass.dat --compare-lowpass low-pass.dat
```

Two distinct recordings from the same publisher provide exploratory evidence.
Without measured as-built and probe/load data, a declared uncertainty, and
separately qualified trials, they do not close Gate 6.
