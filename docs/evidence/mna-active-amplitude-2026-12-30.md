# Active ordered pair: continuous amplitude strata

The [preregistered stimulus](mna-active-amplitude-preregister-2026-12-30.md)
concatenates three copies of the previous step/noise/zero-tail
sequence at gains 1/16, 1 and 4. A single stateful 12288-sample
render per probe is compared to the unreduced full MNA reference;
there are no resets or waveform renormalization between sections.
All six reference solves satisfy the unchanged original-equation
residual bound (worst observed 1.0883e-19). All 156 JS observations
passed the existing reference and terminal limits.

| Gain | JS | Native | Floors above existing limit | Native maxima exactly at floor |
| ---: | ---: | ---: | ---: | ---: |
| 1/16 | 52/52 | 52/52 | 0 | 51/52 |
| 1 | 52/52 | 49/52 | 3 | 51/52 |
| 4 | 52/52 | 46/52 | 6 | 51/52 |

All nine native refusals occur at the exact nearest-binary32
floor, as predicted. The 1x refusals are the three raw voltage
probes (finite follower, finite inverter and inverting holdout).
At 4x these remain refused and the three corresponding Eraw
current probes also exceed the fixed gate. The lower section
passes all 52 native observations but does not establish wider
qualification. Across the whole input, status is incomplete with
147/156 native observations. The 1x result exactly reproduces
the earlier nonimpulse classification; it does not supersede the
separate impulse study.

    python -m scripts.check_mna_active_amplitude
    python -m unittest discover -s tests -p test_mna_active_amplitude.py -v

Two focused tests passed, including a real native follower whose
low-level raw output passes and higher-level scalar floor refuses
under the same physical-unit limits. No output rescaling, threshold
relaxation, product admission, hardware or DAW equivalence.
