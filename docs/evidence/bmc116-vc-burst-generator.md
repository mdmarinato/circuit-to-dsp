# BMC116 VC Burst Generator

[Original author page](https://www.bartonmusicalcircuits.com/vcburst/index.html)
and [five-page documentation](https://www.bartonmusicalcircuits.com/vcburst/documentation.pdf)
describe a 12F683 with count, timed and random modes. The
stated 2.5–25 Hz, count 1–16, time 65 ms–1 s and 50% duty
are functional descriptions, not exact firmware evidence.
The provided page/PDF link no original program. Do not
invent the count mapping, timing or random sequence.
Page 3 prose claims roughly 11 V to 5 V at the gate input;
the drawn 220 kΩ/100 kΩ divider gives 3.4375 V before
diode drop under forced 11 V. Preserve the source
difference. Raster graph/convert both refuse HTTP 422.

[Source intake receipt](../../database/source-revision-audits/bmc116-intake-1080.json).

Full-page schematic review also refuses the dense raster and asks for a crop.

### CP1081 — source numbered role and population audit

The visible schematic assigns all eight 12F683 and fourteen
quad op-amp pin roles, seventeen discrete resistors, four
100 kΩ bussed pull-downs, four B100K tracks, five small
junction diodes plus LED, and seven capacitors.
Pin 4 is the gate-conditioned input, pin 5 output, pins
6/7 frequency/repeat CV and pins 2/3 random/mode.
The regulator symbol is labeled 7805L (VO/GND/VI at
1/2/3), while the BOM names 78L05. The 270 kΩ 15 V
alternative is a source suggestion, not an installed
value. No firmware configuration, ADC timing, native
board connectivity or fitted part is inferred.
[Receipt](../../database/source-revision-audits/bmc116-visible-roles-1081.json).

### CP1082 — Microchip candidate GPIO versus MCLR threshold

The [PIC12F683 data sheet](https://ww1.microchip.com/downloads/en/DeviceDoc/41211D.pdf)
DS41211D identifies all eight source pin roles. Pin 4 is
GP3/MCLR/VPP: GPIO uses TTL thresholds (high ≥2 V at
VDD 5 V), whereas MCLR is a Schmitt-trigger input
(high ≥0.8 VDD = 4 V). MCLRE must be zero to use pin 4
as digital GPIO. The no-drop 11 V source divider bound
3.4375 V is below the candidate MCLR threshold; it does
not by itself qualify GPIO under load. Actual firmware
configuration, timers, clock, ADC sampling and RNG
remain unknown. The candidate ADC source impedance
recommendation is 10 kΩ, not an actual acquisition-time
measurement.
[Receipt](../../database/source-revision-audits/bmc116-pic-candidate-1082.json).

### CP1083 — forced comparator divider with bounded diode graph

The literal 220 kΩ series resistor and source 270 kΩ
15 V suggestion are evaluated with the 100 kΩ bus return,
the prior pinned family-typical forward graph, and ±1 µA
imposed PIC pin sink/source. Of 60 conditions, 48 match
independent DC calculations and 12 fall outside the
forward graph domain. Under a forced 11 V comparator
output and 220 kΩ, the candidate gate is 3.229–3.367 V,
above the candidate GPIO-high minimum but below MCLR-high
at 5 V. Across accepted scenarios, 26 meet the GPIO-high
and four the MCLR-high bound. Actual comparator recovery,
reverse leakage and firmware configuration stay unqualified.
[Receipt](../../database/source-revision-audits/bmc116-gate-divider-1083.json).

### CP1084 — isolated twin CV conditioner and variant limits

The two identically drawn CV conditioners use loaded B100K
main/modulation tracks, 100 kΩ feedback and 220 kΩ
input/reference resistors (270 kΩ alternative under
the source's 15 V suggestion). All 120 DC comparisons
across the two conditional supply/component variants pass
before the clamp. Thirty-four raw outputs exceed 5 V,
24 are negative and one exceeds nominal amplifier rails.
These are boundary conditions requiring clamp and amplifier
evidence, not PIC input values or a firmware mapping.
[Receipt](../../database/source-revision-audits/bmc116-cv-control-1084.json).

### CP1085 — generic external ADC clamps and stress boundary

The literal 1 kΩ series resistor and two external diode
directions are tested under two deliberately generic
forward/slope laws and imposed PIC leakage. All 54 DC
comparisons pass; 40 outputs are outside the nominal
0–5 V range and 24 outside the PIC candidate absolute
voltage rating of −0.3 V to VDD+0.3 V (5.3 V at 5 V).
This compares a hypothetical external clamp only, not
an installed 1N60P curve or PIC internal protection.
Absolute maximum ratings are stress limits, not
functional operation guarantees.
[Receipt](../../database/source-revision-audits/bmc116-adc-clamps-1085.json).

### CP1086 — source RC and generic clamp transient

Add the original 10 nF ADC node capacitor to the
1 kΩ series feed and generic external clamps. Independent
continuous-time integration and ngspice agree in eight
512-frame imposed pulse scenarios (worst 47.57 µV).
Across the more resistive generic clamp scenarios,
474 samples exceed the candidate absolute voltage
boundary. This does not model fitted junction behavior,
PIC internal protection, conversion settling or the
actual firmware sampling schedule.
[Receipt](../../database/source-revision-audits/bmc116-adc-transient-1086.json).

### CP1087 — independent random/mode input pull-downs

Treat each source switch as either disconnected or
connected to the 5 V rail, with the 100 kΩ bus pull-down
and imposed leakage, no internal weak pull-up. All 72
conditional DC cases match and meet the candidate TTL
decision thresholds. Twenty-four conditions nevertheless
have a small negative or above-supply voltage under the
imposed leakage, so nominal range and logic threshold
are distinct. Actual weak-pullup register settings,
switch bounce and firmware-selected modes remain unknown.
[Receipt](../../database/source-revision-audits/bmc116-toggle-inputs-1087.json).

### CP1088 — forced PIC output and source jack loading

The pin-5 signal drives the stipulated unity buffer,
1 kΩ output resistor and a 10 kΩ LED branch. Under five
imposed PIC pad levels, three independent output loads
and two generic LED laws, all 30 DC comparisons pass.
At an imposed 5 V pad and 1 kΩ receiving load, the
source series resistor alone reduces the ideal output
to about 2.5 V. The source's 0–5 V pulse description
is not a guarantee at every load; no actual GPIO drive,
TL074 swing, LED curve or program timing is inferred.
[Receipt](../../database/source-revision-audits/bmc116-output-load-1088.json).

### CP1089 — original artwork amplifier identity discrepancy

The board artwork explicitly labels TL064P, while the
BOM specifies TL074 or another quad amplifier. The
12F683 and 7805L artwork labels match the drawing;
the BOM calls the regulator 78L05. All four tracks are
marked B100K. Six signal/control labels match the
wiring list verbatim; +5/GND artwork correspond to
+5V/GD wording. This corroborates intended roles,
not native continuity or the installed quad identity.
[Receipt](../../database/source-revision-audits/bmc116-board-roles-1089.json).

### CP1090 — distinct TI TL064 and TL074 candidates

The pinned [TI TL06xx](https://www.ti.com/lit/ds/symlink/tl062.pdf)
and [TL07xx](https://www.ti.com/lit/ds/symlink/tl072.pdf)
documents agree on all fourteen quad roles, but specify
200 µA versus 1.4 mA typical per amplifier at the same
±15 V, no-load, 25 °C condition. Four sections alone
would imply 8 mV versus 56 mV across an ideal 10 Ω rail
feed. The artwork TL064P and BOM TL074 are not proof of
a fitted vendor/grade. No extrapolation to the ±12 V
circuit or the comparator timing/recovery is made.
[Receipt](../../database/source-revision-audits/bmc116-quad-candidates-1090.json).

### CP1092 — original firmware acquisition and timing discriminator

The [author ordering page](https://www.bartonmusicalcircuits.com/howtoorder.html)
describes supplying PIC code by email in an international
PCB-only arrangement; the source project identifies the
same author. This is a possible authorized acquisition
route, not confirmation of standalone availability or
permission to redistribute. No order or contact was
made and the original VC Burst program remains absent.
One important future replay case is the published 2.5 Hz
and 50% duty endpoint: its nominal high interval is
200 ms, longer than the stated 65 ms timed window.
Whether the program truncates, completes or suppresses
the final pulse is unknown; do not invent that behavior.
[Receipt](../../database/source-revision-audits/bmc116-firmware-boundary-1092.json).

### CP1093 — candidate 78L05 pin roles and test conditions

The [TI LM78L05 family data sheet](https://www.ti.com/lit/ds/symlink/lm78l.pdf)
SNVS754O identifies the legacy TO-92 candidate roles:
1 output, 2 ground, 3 input, matching the drawing.
The legacy 4.75–5.25 V full-range specification is
conditional on input/load and the documented 0.33 µF
input and 0.1 µF output test capacitors. The original
shows a 10 nF local PIC bypass; the candidate output
capacitor recommendation concerns noise and is not
a claim of instability. Under the candidate voltage
bounds alone the comparator divider would be
0.4318–0.4773 V. Actual regulator identity, capacitor
placement, transient regulation and rail voltage remain
unqualified.
[Receipt](../../database/source-revision-audits/bmc116-regulator-candidate-1093.json).

### CP1094 — passive gate threshold under imposed supply

The literal 100 kΩ/10 kΩ reference divider at 5 V
produces 0.454545 V, rather than assuming prose 0.5 V
exactly. The signal jack has a 100 kΩ bus pull-down.
All 63 independent DC comparisons across three imposed
regulator voltages, seven source levels and three
source impedances pass. The ideal comparator decision
changes with actual loaded input and reference;
the original TL064/TL074 recovery and timing remain
unqualified.
[Receipt](../../database/source-revision-audits/bmc116-gate-threshold-1094.json).

### CP1095 — source rails with asymmetric imposed loading

Each source rail uses 10 Ω, 10 µF and 10 nF. The
positive rail feeds the regulator as well as the
quad supply, so the two loads must not be assumed
identical. Across two imposed supply magnitudes,
independent positive/negative ripple and nine
load pairings, all 324 complex AC comparisons
pass. Actual PIC/regulator current, quad load,
ESR and common ground coupling remain unqualified.
[Receipt](../../database/source-revision-audits/bmc116-rail-rc-1095.json).

### CP1096 — both source CV controls and external clamps joined

Both drawn CV conditioners are now connected to their
respective 1 kΩ/10 nF external generic-clamp nodes in a
single fixed-supply DC experiment. All 24 paired cases
agree at ten nodes (worst 19.58 nV). Across 48
conditional ADC-node voltages there are 24 nominal
range refusals, 18 candidate absolute voltage boundary
refusals and two raw amplifier rail refusals. The
independent conditioner outputs remain distinct; actual
supply coupling, fitted clamp and firmware acquisition
are not established.
[Receipt](../../database/source-revision-audits/bmc116-joined-cv-1096.json).

### CP1097 — conditional acquisition charge-sharing boundary

The PIC candidate example uses 10 pF hold capacitance,
5 pF pin capacitance and an assumed 1 kΩ + 7 kΩ internal
series path. Join the source 1 kΩ feed and 10 nF
external capacitor under an imposed ideal closed
sampling switch. The independent two-state matrix
exponential and ngspice transients agree in 11/12
cases within the 10 µV limit; the remaining 11.17 µV
numerical refusal stays explicit. For a forced 5 V
node with prior 0 V hold, the source-capacitor model
first meets the half-LSB charging criterion at the
10 µs observation, versus 1 µs without the source cap.
These are sampled conditional charge-sharing results;
the actual ADC scheduling, amplifier settling and
firmware acquisition time are unknown.
[Receipt](../../database/source-revision-audits/bmc116-adc-acquisition-1097.json).
