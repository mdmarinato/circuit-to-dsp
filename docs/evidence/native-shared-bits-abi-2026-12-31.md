# Exact-bit policy raw CLAP/VST3 fan-out

The [preregistered ABI policy](native-shared-bits-abi-preregister-2026-12-31.md)
built fresh diagnostic-only native Vult/C++ modules under pinned DPF
4238e1c for rc:0 (192 kHz ordinary), holdout high moderate RLC
(384 kHz prewarp), and holdout low moderate RLC (384 kHz ordinary).
Each has one input and two or three outputs; the C lane uses Nyq1,
R/L use baseline. The generated source/header and standalone identity
match the prior shared report. The two original stimuli and the
low moderate extended impulse reproduce all frozen lane hashes and
the independent candidate, stable and original JS reference hashes.
Actual callback lanes are decoded directly from little-endian
binary32. No decimal approximation is used for the callback gates.

| Selection | Raw ABI/bit/resource checks | Full row gate (numeric at 48 kHz) |
| --- | ---: | ---: |
| rc:0 | 42/42 | 42/42 |
| High moderate RLC | 42/42 | 42/42 |
| Low moderate RLC | 48/48 | 42/48 |
| Total | 132/132 | 126/132 |

All 96 rows at 48 kHz match actual standalone bits and the raw
64-sample latency; all 36 unsupported-rate rows match the explicit
first-output bypass, zero other lanes and zero latency. All
partitions, alias/disjoint, fresh, reset and same-instance rate-cycle
checks pass. There are no newly introduced numeric refusals. The
six original-horizon low moderate impulse rows (18 lane checks)
remain refused, including the unchanged terminal-tail and independent
reference gates. The six separately extended impulse rows pass
all three lanes. No original-horizon decision is overwritten.

Of the 96 supported-rate rows, 90 pass the numeric gate; the
other 36 rows are bypass checks, not numerical measurements.
Across 258 native lane numeric checks, 240 qualify under the new
diagnostic gates. The maximum waveform deviation against candidate
or stable JS is 6.248e-8 V/V. All 96 sustained multitone lane
checks pass at the two frozen amplitudes; maximum coherent relative
errors against candidate/stable are 0.0001324741 dB and
0.000665461 degrees. The accepted impulse maxima are 0.0007415775 dB
and 0.002767337 degrees. The original direct-form J reference is kept
separately: only 60/96 supported-rate rows qualify against J
(the low moderate deck retains its old J comparison failures).

Per complete run, all 332,652 instrumented process callbacks and
three explicit reset callbacks have zero observed calls to the ten
exported allocator functions and zero caller MXCSR control changes.
The positive, missing and inactive guard controls are present and
effective. This bounds only the instrumented APIs/caller control
bits, not every allocation, lock, syscall or real-time deadline.
Timing is recorded separately and is not a performance claim.

Two full reports are byte-identical (711517 bytes), SHA256
`d69da2c11cd0e1cc3c0dd1c5459a2bd58fddc87080100a48286555375b447591`.
The internal owned-builder extraction preserves the prior diagnostic
builder: fresh old 131 builds and 84 raw rows repeat the earlier
entire report byte-for-byte, SHA256
`48c18b13136276504b6c3207c49bb129250bf52e95594a0e6f624c5e22b104c7`.
There are no production path, default, product admission, DAW or
hardware claims. Twelve focused tests pass.

```sh
python -m scripts.check_native_shared_bits_plugin --dpf /path/to/pinned/dpf \
  --out /new/owned/build/dir --development /path/to/report122.json \
  --reference /path/to/report127.json --old /path/to/report133.json \
  --tail /path/to/report135.json --bits /path/to/report141.json \
  --wider /path/to/report143.json --prior /path/to/report145.json --repeat
```
