# BMC114 Diode Break Shaper

[Original author page](https://www.bartonmusicalcircuits.com/dbreak/index.html) and
[five-page documentation](https://www.bartonmusicalcircuits.com/dbreak/documentation.pdf)
identify five diode-clipped bands and a shared break control. Page 3 has the
schematic, page 4 the BOM, and page 5 board illustrations and wiring pads.
The 200 kΩ break feed is drawn for ±12 V; the BOM specifies 270 kΩ for a ±15 V build.
The original allows alternate op amps and clipping diodes, so installed
characteristics cannot be inferred. The PDF graph and conversion routes refuse
the unqualified raster (HTTP 422). No native netlist, full PCB continuity,
diode behavior or physical equivalence is certified. No source artwork or audio
is redistributed.

[Source intake receipt](../../database/source-revision-audits/bmc114-intake-1045.json).

### CP1046 — visible component multiplicity and band routes

Page 3 visibly accounts for all 28 BOM resistors in the original 12 V
variant, eight potentiometers, twelve capacitors, ten clip diodes and ten
op-amp sections. The five bands connect consecutive signed ladder
boundaries. The five 100 kΩ level tracks share pin-1 (inverting input)
and pin-3 (noninverting input) buses; each wiper has a 10 kΩ feed.
Repeated op-amp pin triples are retained as visual roles rather than
guessed package assignments. Multiplicity and role agreement do not
certify the native pin netlist or PCB continuity.
[Receipt](../../database/source-revision-audits/bmc114-visible-roles-1046.json).

### CP1047 — loaded break controls and unloaded ladders

The literal source control circuit uses a 200 kΩ break feed for ±12 V
or the source-specified 270 kΩ variant for ±15 V, a 100 kΩ CV feed
and a pair of unity inverter stages. With imposed ideal devices and
unloaded ladder boundaries, 72/72 independent DC comparisons pass
(maximum error 49.5 nV). Ten reversed and ten zero break conditions
are retained rather than treated as ordered bands. The unloaded
positive full-scale break is 6 V or 5.55556 V respectively at the
electrical endpoint with zero CV. This is not actual TL074 output
headroom or loaded diode-ladder behavior.
[Receipt](../../database/source-revision-audits/bmc114-break-control-1047.json).

### CP1048 — shared five-track mixer with imposed band drives

The five track ends share differential input buses, not independent
weighted summing nodes. The reference solves their common voltage,
five wiper currents and the differential output. Under eight electrical
position vectors and five imposed band vectors, 38/40 independent
DC measurements pass the 10 µV limit. Two all-pin-1 extreme cases
exceed that numeric limit (46.65 and 15.55 µV), while ten cases in
total exceed the nominal ±12 V output boundary. These are separate
refusals, not fitted TL074 behavior. All-centered residual is below
4 fV in the numerical experiment. This forced algebraic mixer is not
the connected clipping ladder or the final zener-limited stage.
[Receipt](../../database/source-revision-audits/bmc114-mixer-dc-1048.json).

### CP1049 — independent finite-gain explanation

The two ideal-reference refusals arise from the stipulated finite
open-loop gain, 10^9, interacting with the shared bus loading. A
separate nodal reference retains both bus voltages and solves directly
for output instead of subtracting nearly equal input voltages.
All 40 cases now agree with the same SPICE deck within 28.5 fV
without changing the 10 µV threshold. The original two ideal
refusals and ten nominal rail refusals remain in the prior receipt
and are carried forward. No actual TL074 gain, swing or accuracy
is established.
[Receipt](../../database/source-revision-audits/bmc114-mixer-finite-1049.json).

### CP1050 — coupled loaded ladder under two generic diode laws

Each band has a 10 kΩ feed and two visible diode directions. A
separate active-set nodal solution includes the shared 100 kΩ ladder
resistors rather than imposing unloaded tap voltages. All 44 DC
comparisons using two explicitly generic piecewise-linear diode laws
meet the 1 µV limit (worst 0.410 pV). Only four retain the unloaded
signed threshold ordering; 40 conditional loaded cases do not.
These are not certified 1N60P characteristics or a measured
module failure. Dynamic capacitors, fitted diode behavior,
op-amp drive/headroom and physical topology remain unqualified.
[Receipt](../../database/source-revision-audits/bmc114-loaded-ladder-1050.json).

### CP1051 — four ladder capacitors and conditional dynamic paths

The four visible 100 nF tap capacitors are added to the generic
loaded ladder. Independent continuous-time integration with adaptive
DOP853 solves the four tap states and all five algebraic band nodes
under eight piecewise-linear input scenarios (1,536 frames each).
All 8/8 match ngspice within 100 µV (worst 12.43 µV).
Every tested scenario contains samples that violate the unloaded
signed ordering; these refusals are preserved. The original fitted
junction dynamics, actual op-amp loading and complete circuit remain
unqualified.
[Receipt](../../database/source-revision-audits/bmc114-ladder-transient-1051.json).

### CP1052 — conditional final anti-series zener feedback

The drawing has a 100 kΩ input, 120 kΩ feedback resistor, an
anti-series nominal 5.1 V zener pair, and 1 kΩ output resistor.
A symmetric, explicitly generic terminal law includes one reverse
and one forward drop, not a claimed 1N4733 fit. Under two generic
forward/slope assumptions, eleven imposed mixer voltages and two
loads, all 44 independent DC comparisons pass the 2 µV limit.
Twenty-four loaded outputs exceed the prose's nominal ±5.1 V
boundary under these assumptions. This is not physical proof
of a limiting-voltage discrepancy; actual diode curves and
amplifier headroom remain unknown.
[Receipt](../../database/source-revision-audits/bmc114-zener-feedback-1052.json).

### CP1053 — joined conditional DC path

Join the five generic loaded clip nodes through imposed ideal
followers to the finite-gain common-bus mixer and generic
anti-series zener feedback. The independent algebraic reference
and single joined SPICE deck agree at all 15 probe nodes in
60/60 cases (worst 1.883 pV). Of these, 48 violate unloaded
threshold ordering, eight exceed nominal mixer rails, and 18
exceed the nominal final ±5.1 V boundary. These are separate
conditional refusals. Neither generic device laws nor ideal
followers eliminate missing original package/PCB/pot evidence.
[Receipt](../../database/source-revision-audits/bmc114-joined-dc-1053.json).

### CP1054 — joined conditional transient

The four capacitor states now drive the same finite-gain mixer
and generic final feedback law in one transient SPICE deck.
Eight 1,536-frame piecewise-linear scenarios meet the declared
1 mV bound at fifteen nodes (worst 74.32 µV), including 36.12 µV
maximum output error. In these synthetic comparisons there are
1,447 mixed-output samples outside the nominal ±12 V bound and
3,506 final samples outside the nominal ±5.1 V bound.
Centered controls cancel at the ideal differential stage.
These are not actual saturation or installed-device claims.
[Receipt](../../database/source-revision-audits/bmc114-joined-transient-1054.json).

### CP1055 — artwork dual-device label discrepancy

The original page-5 board overview visibly identifies two TL074P
quad footprints and a **TL062P** dual footprint. The page-4 BOM
instead specifies **TL072**. The source allows alternatives;
neither marking proves the installed device. The 200 kΩ artwork
resistor is compatible with the 12 V drawing and does not establish
the 270 kΩ 15 V BOM variant. All four visible off-board pad labels
(IN, 0V, PCV, OUT) agree with the page-5 wiring text; the four-pin
power connector markings are +V/GND/GND/−V. Actual numbered jack
contacts, fitted op amps and continuity remain unqualified.
[Receipt](../../database/source-revision-audits/bmc114-board-roles-1055.json).

### CP1057 — explicit electrical input track and source loading

The A100k source input track is tested at five electrical fractions,
three imposed source impedances, positive/negative drive and two
conditional receiver loads (open and 1 MΩ). All 60/60 independent
DC cases pass the 10 nV limit. The A marking does not supply a
measured shaft-to-resistance law, and the hypothetical receiver
does not qualify actual amplifier input impedance.
[Receipt](../../database/source-revision-audits/bmc114-input-loading-1057.json).

### CP1058 — both visible supply filters

Each original supply path contains a 10 Ω series resistor,
10 µF bulk capacitor and three 10 nF bypass capacitors.
Under independent imposed rail ripple, two nominal rail
magnitudes and three imposed load conditions, all 108 complex
AC comparisons pass the 10^-10 V/V bound. The idealized
common ground does not qualify actual dual/quad device current,
ESR, supply coupling or board continuity.
[Receipt](../../database/source-revision-audits/bmc114-rail-rc-1058.json).

### CP1059 — two distinct TI manufacturer candidates

[TI TL062](https://www.ti.com/lit/ds/symlink/tl062.pdf), SLOS078N,
and [TI TL072](https://www.ti.com/lit/ds/symlink/tl072.pdf),
SLOS080W, specify the same eight dual PDIP pin roles. Both have
separate CP/IP orderables; the source does not name the fitted
suffix. At the documented ±15 V, 25 °C, zero-output/no-load
condition, typical per-amplifier current is 200 µA versus 1.4 mA.
For two amplifiers alone, an ideal 10 Ω series rail drop would
be 4 mV versus 28 mV (not the whole board current). No
extrapolation to ±12 V or equivalence of device dynamics is
made, and the original discrepancy remains unresolved.
[Receipt](../../database/source-revision-audits/bmc114-dual-candidates-1059.json).

### CP1060 — centered-track holdout and shared-bus mutant

One centered track can contribute a nonzero final output when a
different common-bus track is off center. A closed-form basis
holdout drives only a centered track, with the off-center track
held at either electrical endpoint. Across 80 distinct signed
basis cases plus ten all-centered nulls, all 90 independent DC
measurements agree within 1 µV (worst 66.72 nV); the hypothetical
independent-per-band mute approximation is rejected in all 80
off-center cases. For fractions (1, .5, .5, .5, .5) and imposed
drives (0, 1, 0, 0, 0) V, the ideal shared bus is +0.085470 V,
mixer −0.854701 V and final +1.015486 V into 100 kΩ with inactive
generic zeners. These are deliberately imposed band drives,
not a claim that the original connected ladder produces that
basis waveform. All-centered remains a valid ideal null.
[Receipt](../../database/source-revision-audits/bmc114-centered-leakage-1060.json).

### CP1061 — exact candidate diode test conditions

[TIP Semiconductor 1N60P](https://www.tipsemi.com/images/upload/Product/DiodeRectifier/Small%20Signal%20Schottky%20Diode/1N60P.pdf)
is a silicon Schottky candidate, with a minimum forward current
of 4 mA at 1 V and maximum reverse current of 50 µA at 10 V.
The prior generic ladder's largest conditional branch current
was 1.857 mA. Neither a single forward bound nor the source
allowing other Schottky parts fixes the actual low-current law.
[Vishay 1N4733A](https://www.vishay.com/docs/85816/1n4728a.pdf)
specifies its nominal 5.1 V at 49 mA, and the knee impedance
at 1 mA. The prior generic final-stage peak current was only
52.48 µA, below even that knee test condition. The source
does not name the vendor or A suffix. Neither fitted current
law nor dynamic behavior is qualified.
[Receipt](../../database/source-revision-audits/bmc114-diode-candidates-1061.json).
