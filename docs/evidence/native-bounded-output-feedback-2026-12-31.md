# Constrained causal output-residual feedback

The [preregistered constrained experiment](native-bounded-output-feedback-preregister-2026-12-31.md)
measures all fourteen frozen rows and all seven realizations (98
actual native captures). All prior unbounded reference, waveform
and bit witnesses replay exactly, including the two high narrow
sustained absolute refusals. All constrained variants retain the
same pre-output binary64 stream and compiled upstream identity.
Every emitted bit, residual state and correction, saturation and
impossible flag replays independently. All partition/fresh/reset
witnesses and bit corruption negatives pass.

| Candidate | Targets recovered | Controls preserved | Corrections | Saturations / impossible |
| --- | ---: | ---: | ---: | ---: |
| Unbounded policy | 0/2 | 12/12 | — | — |
| 70 nV carry | 2/2 | 12/12 | 978 | 0 / 0 |
| 70 nV reset | 1/2 | 12/12 | 617 | 0 / 0 |
| 75 nV carry | 2/2 | 12/12 | 631 | 0 / 0 |
| 75 nV reset | 1/2 | 12/12 | 424 | 0 / 0 |
| 80 nV carry | 2/2 | 12/12 | 364 | 0 / 0 |
| 80 nV reset | 1/2 | 12/12 | 297 | 0 / 0 |

All three bounded carry variants clear the two absolute refusals
without impairing the twelve frozen controls. The **70 nV carry**
candidate has the largest observed absolute safety margin:
maximum actual waveform deviation against C/S is 7.432e-8 V/V
(previous maximum 1.152e-7); largest pre-output deviation is
6.999861e-8, residual state 1.365636e-7, well within its fixed
2.8e-7 state bound. The capacitor and inductor target stable
waveform maxima are 7.101408e-8 and 7.430467e-8 respectively.
Inductor coherent gain/phase against S are 0.000016176 dB/
0.003298128 degrees (within the unchanged limits).

Reset-on-correction variants recover the absolute error but
introduce an inductor coherent refusal (70 nV reset:
0.05889158 dB / 0.14830867 degrees). Carrying the quantization
debt matters for low-transfer-frequency behavior. Zero saturation
and impossible flags are an observed bounded-corpus result, not
a proof for arbitrary amplitudes. All prior unbounded refusals
are retained, and there is no relaxation of either gate.

For the next prospectively fixed wider test, choose the smallest
cap of the complete-pass candidates, 70 nV carry, to maximize
the tested absolute margin. This is selection on a development
subset, not independent qualification. It must preserve the
entire frozen cohort, including measured larger-amplitude and
extended/short horizon results, and independently check aggregate
conservation, negative controls, bounded state, bit identity and
any cap-impossible events. No product, release or DAW admission.

Two complete actual reports are byte-identical (360453 bytes), SHA256
`60e397f48fe80cba5f6c6429b7fa0cfc4083c413d3f93e6e1e4ddc7167d9ba32`.
Eight focused tests pass.

```sh
python -m scripts.check_native_bounded_output_feedback \
 --plan /path/to/exact-149-plan.json --scalar /path/to/exact-150-report.json \
 --sustained /path/to/exact-152-report.json --attribution /path/to/exact-154-report.json
```
