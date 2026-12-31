# Preregistered nominal-frequency rate study

Base: merged main `20372cbbb918db9865b120a34c72daa1eb6012de`.
The integrated RC report matched the compiled filter to bilinear-mapped
ngspice but the low-pass magnitude differed from its continuous
nominal-frequency response by 1.375 dB near 10 kHz and 12.998 dB at
21.6 kHz. This study separates numerical implementation accuracy from
frequency mapping. It is not a product rate, resampler or qualification
change.

## Frozen population

Use three authored physical series networks, with all voltage-drop
outputs; the RC is the existing 10 kΩ / 100 nF reference:

| Family | R | L | C | Observations |
| --- | ---: | ---: | ---: | --- |
| RC | 10 kΩ | none | 100 nF | C low-pass, R high-pass |
| Moderate RLC | 470 Ω | 10 mH | 100 nF | C, R, L voltage drops |
| Higher-Q RLC | 47 Ω | 10 mH | 100 nF | C, R, L voltage drops |

For each physical family use nominal values and four tolerance draws.
Generate them with a single unsigned 32-bit LCG seeded `0x5eeda123`,
`state = (1664525*state+1013904223) & 0xffffffff`. Family order
is table order; draw order 1–4; component order R, L (when present),
C. Each R draw is `state % 1001 - 500` basis points (±5%);
each present L/C draw is `state % 2001 - 1000` basis points (±10%).
Compute the perturbed nominal value, use round-trippable positive
numeric literals, and record the original input hashes. Do not replace
draws or silently skip a failed case. Fifteen decks and forty output
observations are intended.

For RC use the cutoff `1/(2*pi*R*C)`; for RLC use the undamped
natural frequency `1/(2*pi*sqrt(L*C))`. Frequencies are the union
of 41 log-spaced points from 20 Hz to 20 kHz inclusive, explicit
100, 1000, 5000, 10000, 15000, 20000 and 21600 Hz, plus 0.98,
1 and 1.02 times each network's own anchor (include only if within
20–21600 Hz). The nominal band is 20–20000 Hz; 21600 Hz is a
separately reported edge diagnostic.

## Comparison

Compare four internal rates 48000, 96000, 192000, 384000 Hz and
two mappings: ordinary bilinear `k=2*rate`, and anchor prewarped
`k=(2*pi*anchor)/tan(pi*anchor/rate)`. A single global mapping
is used for each transfer, not fitted to individual frequency points.
The independent analog reference is the oriented series impedance
divider, compared against ngspice using direct nominal frequency
and all eight mapped grids `k*tan(pi*f/rate)/(2*pi)`. Use the
input node as unit AC, measure the actual internal node(s) and
capacitor voltage, and derive each series voltage drop by subtraction.
The physical reference comparison must meet complex error
`2e-10 + 1e-8*abs(expected)` for each observed voltage.

Separately derive discrete coefficients by polynomial substitution
and evaluate their complex transfer at the declared internal rate.
Record stable binary64 poles and test mapped agreement against
ngspice using the same complex allowance. Preserve every
incomplete/blocked observation. Record maximum absolute gain and
phase differences from **nominal** continuous response, at the
worst frequency. Use a prospective *diagnostic* target of
0.5 dB and 1 degree over 20–20000 Hz, and report the minimum tried
rate meeting both for each mapping (null if none). Report edge
gain/phase separately. A rate can only meet the research target
if its reference and mapped comparison are complete. No new
production threshold follows from this experiment.

## Compiled spot checks

For nominal decks only, compile a separate fixed-coefficient Vult
diagnostic with direct-form state and interpret the impulse at its
declared internal rate. Check the following frozen selections
(`ordinary`/ `prewarp`): RC C 48/192 kHz ordinary and 192 prewarp,
RC R 48/192 ordinary, moderate RLC C 48/192 ordinary and 192 prewarp,
higher-Q RLC R 48/192/384 ordinary, higher-Q RLC L 192 prewarp
(twelve selections). Use 16384 impulse samples and require the final
256 samples have peak at most 1e-12. Compare compiled complex
response against the independently computed discrete response
with the current RC implementation limits (maximum 0.001 dB and
0.01 degree). Retain failures and source/compiler/impulse hashes.
The primary compiled target here is JavaScript. Native float32
stability, real host resampling, stop-band aliasing, latency, CPU,
DAW and hardware are separate future gates. No change to ordinary
CLI/export, sampling, capture or product admission.
