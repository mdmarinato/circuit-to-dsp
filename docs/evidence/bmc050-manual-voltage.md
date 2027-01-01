# BMC050 Manual Voltage: original source boundary

Original [author page](https://www.bartonmusicalcircuits.com/manvolt/index.html)
and [2017-06-11 documentation](https://www.bartonmusicalcircuits.com/manvolt/documentation.pdf)
have pinned identities in the [intake receipt](../../database/source-revision-audits/bmc050-intake-939.json)
and [replay](../../scripts/check_bmc050_intake.py). The four-page
document includes the schematic on page 2, BOM and board renderings.
Both graph and conversion remain HTTP 422; the schematic review
does not assign an exact graph.

The original visible drawing connects CD4066 pin 8 to the
first TL072 follower output **before** the 1 kΩ D output
resistor. The author's explanatory prose places the CD4066
tap **after** that resistor. Both are retained; the actual
PCB tap is not confirmed. The sample switch has visible pins
8/9 (signal), 6 (control); the trigger switch 4/3 (signal),
5 (control). Supply pins 14/7 are visible. The remaining
six switch contacts are unshown, not invented. The voltage
track, sample/track and slew controls, gate and trigger, and
four D/S/G/T outputs remain distinct. No physical switch,
threshold, regulator, timing or whole-circuit DSP is qualified.

## Visible schematic inventory (CP940)

[Receipt](../../database/source-revision-audits/bmc050-visible-connectivity-940.json)
and [replay](../../scripts/check_bmc050_visible_connectivity.py) record
87 visible logical terminal incidences. The resistor counts
(6 × 1 kΩ, 2 × 100 kΩ, 2 × 10 Ω) and capacitor counts
(4 × 0.01 µF, 1 × 0.22 µF, 2 × 10 µF) match the BOM.
All eight TL072 numbered roles, both CD4066 visible sections
and supply, regulator symbol, LEDs, button, selector,
potentiometers, numbered X1 and visible MOTM contacts are
kept distinct. The MOTM contact numbers, unused CD4066
pins and actual PCB sample tap remain unqualified. Count
agreement is not continuity or complete-graph approval.

## Two source tap alternatives under DC loading (CP941)

[Receipt](../../database/source-revision-audits/bmc050-sample-tap-dc-941.json)
and [replay](../../scripts/check_bmc050_sample_tap_dc.py) distinguish
the visible pre-resistor sample tap from the written
post-resistor alternative. Five voltage-track electrical
fractions, three direct output load states and three
hypothetical resistive tap load states yield 90/90 finite
ideal comparisons at 100 nV (maximum 8.89e-16 V).
At maximum knob and 10 kΩ direct load with high-impedance
tap, the two possible sampled voltages differ by
0.454545 V. The finite gain follower has ideal output
drive; a resistive tap load is a diagnostic, not the
actual switched storage capacitor. Neither alternative
is certified as the physical board connection.

## Conditional trigger RC transient (CP942)

[Receipt](../../database/source-revision-audits/bmc050-trigger-rc-942.json)
and [replay](../../scripts/check_bmc050_trigger_rc.py) compare the
original 100 kΩ and 0.01 µF high-pass control path (1 ms
time constant) against an analytic first-order finite-ramp
response. Three edge durations, two hold durations and two
imposed gate amplitudes yield 12/12 cases of 12,000 samples,
maximum error 2.97e-8 V against 20 µV. Halving the capacitor
is detected with 1.249 V error. The isolated passive node
also goes negative on release. That is not an allowed
CD4066 pin voltage or evidence of real trigger behavior:
actual input clamps, gate drive, switch thresholds and
trigger duration remain unqualified.
