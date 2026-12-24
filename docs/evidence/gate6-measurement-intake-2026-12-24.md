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
