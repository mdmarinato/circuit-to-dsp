# Local native plugin regression matrix (Linux)

Rebuilt the unchanged supported plugin source paths at checkpoint
113 (`28a4788a8056d68341ec7d3c93b8c7e13f612ed0`) from the pinned
[DPF SDK](https://github.com/DISTRHO/DPF/tree/4238e1c7f0351bbe488d79f0899c540543ac7583).
The local SDK was a fresh detached checkout; Python 3.12.16,
NumPy 2.3.5 and isolated Pedalboard 0.9.26 match the significant
CI dependency versions. No plugin was installed into a DAW
or distributed. This revalidates existing supported profiles,
not the new experimental joint residual feedback implementation.

| Existing source/profile | Actual local build and headless tests |
| --- | --- |
| Monotron delay, CGS26, differential drive | 3 VST3, 3 CLAP, 3 LADSPA builds. Native minimal host VST3 entry, CLAP signal, LADSPA signal/reset/bypass and Pedalboard VST3 rendering, dry/wet and bypass pass for all three. |
| BMC011 nominal | Actual CLAP and VST3 traces bit-identical to each other, reblocked VST3 bit-identical; max vs compiled Studio JS 5.961e-8, RMS 5.565e-10 V/V. Exact bypass at 44.1 and 96 kHz. |
| Two-reservoir leveler (nominal and changed resistor) | 4 stimulus comparisons for each of two native formats (28,320 and 67,200 frames per profile), zero max/RMS error versus generated C99. Profile separation 0.00359641 V/V; CLAP fresh/reset and 64/257/511-frame partitions exact. Both hosts bypass exactly at 44.1 / 96 kHz. VST3 gain/mix checks pass. |
| Feed-forward compressor | 96,000 frames, zero max/RMS error vs Studio C99 in both formats, exact reset/reblock and unsupported-rate bypass; automated VST3 wet/gain passes. |
| Schmitt instrument | 22 actual CLAP-to-C99 numeric MIDI/control comparisons, max error 0, 32/44.1/48/96 kHz including supported/unsupported-rate controls; no demo music or audio asset generated. |

The VST3 rendering inputs are technical authored test signals.
Pedalboard emits the known DPF retained-child teardown warnings
despite the numeric and control checks passing; see the
[separate controlled leveler teardown probe](vst3-teardown-lifecycle-2026-12-24.md).
Do not claim a clean lifecycle for every host, an actual DAW
session, editor compatibility, other OS support or physical
hardware fidelity.

Reproduction entry points: `scripts/build_plugin.py`,
`plugins/check.cpp`, `scripts/check_vst3.py`,
`python -m scripts.check_bmc011_nominal_plugin`,
`python -m scripts.check_leveler_plugin`,
`python -m scripts.check_compressor_plugin`, and
`python -m scripts.check_schmitt_plugin --numeric-only`;
supply the pinned SDK and fresh output directories as requested
by their existing CLIs. Each command completed successfully.

Local generated evidence SHA-256:

- BMC011 qualification JSON: `9dad4c809d48df3a4256208b38f9f76086b0da58d492cb08d4d05e269b6364dd`.
- Leveler qualification JSON: `b41acb48b96e8aa11f381f9bd4c47f6bd94306c1d4b5082084efcf6b2121156b`.
- Compressor qualification JSON: `e6553cf003bea8c4fc47edf92cd6e1ff191c28ea9ae00ce2fef0a3d6544b0d6d`.
- Schmitt qualification JSON: `e0beeb9f13e5d9a77cb4baaf83fb93bac0c388f906aa25deac8361477a068080`.

The next multirate research front is separately
[preregistered](native-spectral-dynamics-preregister-2026-12-31.md).
