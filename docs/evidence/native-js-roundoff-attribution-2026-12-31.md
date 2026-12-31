# Independent high-precision JS roundoff attribution

The [preregistered attribution](native-js-roundoff-attribution-preregister-2026-12-31.md)
replays four refused higher-Q RLC observations and four matched
passing controls from the [exact common-rate cohort](native-adaptive-rate-2026-12-31.md),
all at 384 kHz ordinary. Original direct-form compiled JS (J)
and candidate compiled JS (C) reproduce all 16 frozen trace
hashes and the corresponding candidate compiler identities.

D is an independent Decimal difference equation using physical
component values and exact ordinary bilinear constants. R
uses the exact rounded coefficients from the original binary64
direct form, evaluated with the same independent Decimal
difference equation. The frozen actual binary64 interpolator
input is identical for all four paths. The Decimal 70/90-digit
high-rate outputs agree after binary64 rounding and independent
long-double causal FIR/downsampling (zero measured deviation).
Both independent impulse references agree with discrete
spectral theory, worst 4.684e-9 dB and 4.579e-10 degree.

| Residual, max across all 16 measured traces | V/V |
| --- | ---: |
| R − D (rounded polynomial coefficients) | 2.101e-14 |
| J − R (original compiled recurrence) | 1.136251e-9 |
| C − D (candidate vs independent physical coefficients) | 1.799e-14 |
| C − R (candidate vs independent rounded coefficients) | 2.744e-14 |
| C − J (original frozen agreement gate) | 1.136232e-9 |

Signed components at each actual worst sample are retained;
the additive closure residual is zero at the measured precision.
The discrepancy is dominated by binary64 roundoff in the
original compiled direct-form recurrence, not rounded
coefficients or the ordered candidate. For these observations,
the candidate is much closer to the independent reference,
but **all four original JS agreement refusals remain**.

All eight observations and both stimuli were measured with
reliable independent references, not a subset selected after
measurement. Four controls reproduce their original passes and
four reproduce their original refusals. This attribution
does not establish that the candidate meets an independent
reference on every circuit or authorize dropping the original
gate. A separately preregistered alternative, independently
derived and numerically stable JS reference must be checked
against high precision across the complete 40-output cohort
before a different diagnostic qualification contract is
considered. The existing stable product and original
reference/gate are unchanged.

Twelve focused unit tests passed. Reproduce:
```sh
python -m scripts.check_native_js_roundoff --prior /path/to/exact-checkpoint-122-report.json
```

Two complete measured experiments were byte-identical (32540
bytes, SHA256
`be23d10aaba2dc6eb8751825780dfa334e0c7c216e609742180cd50202c3df2f`).
