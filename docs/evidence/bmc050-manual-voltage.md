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

## CD4066B candidate pin and 5 V specification boundary (CP943)

The [TI CD4066B manufacturer datasheet](https://www.ti.com/lit/ds/symlink/cd4066b.pdf)
(SCHS051J, August 2024, pp. 3–8) is pinned in the
[receipt](../../database/source-revision-audits/bmc050-cd4066-candidate-943.json)
and [replay](../../scripts/check_bmc050_cd4066_candidate.py).
Its 14 pin roles correspond to the eight visible contacts;
the other six candidate pin functions do not identify
their board nets. At 5 V the specified peak on-resistance
is 470 Ω typical, 1050 Ω maximum at 25 °C and 1300 Ω
maximum at 125 °C, under the datasheet fixture conditions.
The advertised 125 Ω typical value is for 15 V, not 5 V.
The candidate control low maximum is 1 V and high minimum
3.5 V; recommended control input interval is 0–5 V.
Four of twelve CP942 passive positive peaks reach the
candidate high specification, and all twelve passive
release minima fall outside the recommended interval.
These are conditional domain checks, not a threshold,
pulse timing, clamp model or installed-device proof.

## Closed sample path AC with constant candidate resistances (CP944)

[Receipt](../../database/source-revision-audits/bmc050-sample-closed-ac-944.json)
and [replay](../../scripts/check_bmc050_sample_closed_ac.py) keep
the two tap hypotheses separate. The switch is imposed
as a constant resistor at 470, 1050 and 1300 Ω from the
candidate 5 V peak-resistance specifications, not modeled
as an actual nonlinear switch. Three slew resistances
(0, 100 kΩ, 1 MΩ), three paired output load states and
nine frequencies give 486/486 comparisons of D, tap,
storage and S at 100 nV/V. Maximum error 7.86e-16 V/V.
The 0.22 µF storage capacitor, two 1 kΩ output series
resistors and both ideal followers are preserved. The
closed-phase model does not determine gate/trigger
selection, charge injection, hold leakage or the actual
board tap.

## Closed-phase finite-ramp acquisition (CP945)

[Receipt](../../database/source-revision-audits/bmc050-sample-closed-transient-945.json)
and [replay](../../scripts/check_bmc050_sample_closed_transient.py)
compare the two sample tap alternatives in an explicitly
closed constant-resistance phase. Three switch/slew corner
pairs and two output-load pairs give 12/12 independent
first-order finite-ramp comparisons, 19,200 frames each,
at 48 kHz across D, tap, storage and S. The maximum
difference is 9.17 µV against the fixed 20 µV limit.
The post-resistor hypothesis retains transient loading
at D, not just a reduced voltage scaling. The selected
phase is imposed for the whole test, not a claim of
the duration produced by the original gate or trigger.

## Open-phase storage sensitivity (CP946)

[Receipt](../../database/source-revision-audits/bmc050-open-hold-946.json)
and [replay](../../scripts/check_bmc050_open_hold.py) compare
the original 0.22 µF capacitor with initialized voltages
1 V and 4 V, zero or 1 MΩ slew track and five imposed
signed current values (−100 nA, −1 nA, zero, +1 nA,
+100 nA). The current is a diagnostic hypothesis, not
a CD4066 leakage rating at 5 V. Twenty cases of 4,096
frames each at 4,096 Hz agree at the three observed nodes
within 7.43e-11 V (20 µV limit). At zero current the
ideal hold is constant; ±100 nA gives approximately
±0.4544 V drift over the observation. Actual leakage,
charge injection, opamp input bias and storage capacitor
dielectric behavior are unqualified.

## Conditional loaded gate and trigger high phase (CP947)

[Receipt](../../database/source-revision-audits/bmc050-gate-trigger-loads-947.json)
and [replay](../../scripts/check_bmc050_gate_trigger_loads.py) retain
the separate 1 kΩ output and LED branches and the 100 kΩ
selector load. With an imposed gate high, three constant
candidate on-resistances, two hypothetical forward LED
voltage pairs, three output-load pairs and both selector
states, 36/36 DC comparisons agree (maximum 8.89e-16
in volts/amperes). But none of the 36 imposed trigger cases
meet the TI CD4066B application condition for avoiding
additional supply current through a signal input pin
(0.8 V maximum switch drop, datasheet p. 16, pin 4 to
pin 3 direction). The simplified constant-resistance
and fixed-LED models cannot establish actual supply
current, threshold, trigger output or installed behavior.
Both numerical agreement and 36/36 domain refusals are
preserved independently.
