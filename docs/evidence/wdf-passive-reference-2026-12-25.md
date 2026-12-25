# Passive WDF: pinned third-implementation check

This is selected numerical evidence on source
`c224f898c31484e411cf2924b24185ca5787f195` (tree
`bb8b990b0370d19ee92e99c73cf8588c0275e08d`), not a new release
qualification. No Vult or C++ implementation, tolerance, or circuit
fixture changed.

The previously optional WDF library test ran using the exact
[ChowDSP single header](https://github.com/Chowdhury-DSP/chowdsp_wdf/blob/3c9265b73f441f79f66cd7f9e3625f56c0e99881/single_include/chowdsp_wdf/chowdsp_wdf.h)
at commit `3c9265b73f441f79f66cd7f9e3625f56c0e99881`, SHA-256
`f4ed8c854314cc6943cc9c92295ab8f5117e6c7e94b3e250f3d2cf3d3967d4e6`.
It was compiled locally, not included in any generated export.

All 14 WDF unit tests passed, without skips. These include an independent
convolution check of the oversampled host path, a one-frame delay mutant,
an altered resistor, and a floating-probe bridge. A separate comparison
exercised eight passive trees and the RC bridge over 64 frequency points
per rate (48/96/192/384 kHz) plus the eight-times oversampled 48 kHz path.
The optional comparator runs **only** on trees; attaching it to the RC
bridge correctly refused that request. The bridge still passed the built-in
multiport comparison without it. The ideal Sallen–Key and variable RC
cases stayed unsupported in WDF. A one-bit change to the supplied header
was refused.

| Comparison | Worst observed discrepancy |
| --- | --- |
| Generated C++ vs ChowDSP, across eight trees and four rates | 2.11 × 10⁻¹⁵ peak sample difference |
| Generated C++ vs compiled Vult, nine circuits at 48 kHz | 1.46 × 10⁻¹¹ peak sample difference |
| Native-rate WDF vs bilinear-mapped ngspice | 4.26 × 10⁻⁸ dB / 1.47 × 10⁻⁷° |
| 8× oversampled 48 kHz WDF vs mapped ngspice | 0.000033 dB / 0.00000012° |

At the original analog frequencies, the largest stopband magnitude
difference was 18.25 dB with native 48 kHz; the eight-times path reduced
the maximum across this set to 0.157 dB, with 64 frames of declared latency.
The native and oversampled rows are not listening or performance tests.
The test measured the loaded `libngspice.so.0.0.12`, SHA-256
`8b24e526865425243ee57efa9dcbdde99e7220393eb77a1ab863e849a2e0d761`.
The first run reached the comparisons but could not emit its receipt
because the shared library was not installed as a named Debian package.
The repeat recorded the loaded library directly; it did not change the
numerical checks.

With normal dependencies and the pinned header available:

```sh
set -e
CHOWDSP_WDF_HEADER=/path/to/chowdsp_wdf.h python -m unittest discover -s tests -p test_wdf.py
for name in rc_low_pass rc_high_pass loaded_rc loaded_rl parallel_resonator \
            series_rlc series_rlc_band_pass series_rlc_high_pass; do
  python scripts/compare_wdf.py --header /path/to/chowdsp_wdf.h "examples/$name.cir"
done
python scripts/compare_wdf.py examples/bridge_rc.cir
```

The checks use compiled numerical impulses and small-signal ngspice AC;
they do not audition audio. The third implementation shares the
reduced tree with the generated kernel, so agreement between the
two scattering implementations cannot establish a correct import.
Neither it nor the separate small-signal reference establishes nonlinear,
measured hardware, DAW or real-time parity.
