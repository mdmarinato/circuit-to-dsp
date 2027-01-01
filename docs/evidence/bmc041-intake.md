# BMC041 CV spreader: original dated source

The [author's project page](https://www.bartonmusicalcircuits.com/cvspread/index.html)
links the five-page
[build document](https://www.bartonmusicalcircuits.com/cvspread/documentation.pdf)
dated literally 3-7-2016. CP785 pins exact author assets,
not source artwork or audio.

The page-3 drawing contains two A100K controls, SPREAD driven
by +12 V and CVATTN driven by CVIN, a paired unity inverting
sum, a separate gain-of-two noninverting amplifier, and
a main input buffer with 100 kΩ shunt. It retains four
independent outputs +1, +2, −1 and −2: two cascaded
unity-inverting sums and two differential sections, each
with its own 1 kΩ output series resistor. The BOM specifies
two TL074 packages and one TL072 package, ten signal sections,
26 × 100 kΩ resistors, four × 1 kΩ and two × 10 Ω.

The BOM explicitly recommends logarithmic A100K controls while
noting the PCB is marked for linear taper. The actual fitted
potentiometer and mechanical taper are unknown; electrical
fraction testing cannot establish physical knob tracking.
The project page describes 12/15 V compatibility, while
the photographed drawing is ±12 V; the spread ranges must
not be assumed identical. Native repeated TL074 package
membership and numbered external jack contacts are absent.

Actual original PDF graph/convert refusals are HTTP 422;
page 3 review returns `needs_review`. No complete DSP
or physical claim is made.

CP786: actual finite-ideal DC bench retains both loaded pot
dividers, the 100 kΩ main shunt, all ten amplifier sections,
both single/double spread paths, four distinct 1 kΩ outputs
and simultaneous receiver loads. Of 80 configurations across
two rail variants and five electrical fraction pairs, 22
require an ideal internal output at or beyond a supply rail
and are refused, not simulated as physically clipped values.
Of the 58 feasible-by-necessary-rail-bound tests, 57 meet the
fixed 100 nV numerical guard. One ±15 V case at main/CV +5 V,
quarter controls and asymmetric output loading differs by
114.3 nV; this refusal is retained. Changing only the −2
feedback resistor to 47 kΩ differs by 0.8833 V. Being inside
the supply boundary does not establish actual TL07xx output
headroom, physical clipping, control taper or fitted device.

CP787: separate rerun of the single CP786 numerical refusal
and seven adjacent ±15 V controls with explicit tighter
ngspice tolerances (reltol 1e-10, abstol 1e-14, vntol 1e-10),
no component change. An independently solved 60-digit
loaded-pot nodal reference agrees with the original
double-precision oracle to within 1.78e-15 V. The stricter
simulation returns the same errors: seven controls pass,
the original 114.283 nV mismatch still exceeds the unchanged
100 nV guard. All 22 prior rail refusals remain. The result
does not establish the cause inside the simulator or justify
altering the qualification threshold.

CP791: original visual component population independently
reconciled against BOM: 32 resistors (26 × 100 kΩ, four
1 kΩ, two 10 Ω), eight capacitors, two pots and three
op-amp packages. All eight TL074 repeated signal-unit
groups, both TL074 power-pin pairs, all eight TL072
pin roles, the four independent output paths, both pot
pin groups and ten numbered X1 power contacts account
for 132 logical terminal incidences in the Eurorack
variant. The native membership of repeated TL074 units
and off-panel jack/MOTM pin numbers are not inferred.
Omitted component, wrong spread-sum node, swapped
differential input and reversed bulk polarity mutations
are rejected. Actual native PCB continuity and physical
fidelity remain unqualified.

CP792: independent exact rational affine coefficients for
all 14 finite-ideal probes and ten internal amplifier outputs.
For a continuous rectangular input domain with each main/CV
input in ±1 V, the exact absolute extremum is attained at a
corner. Of 20 fixed rail/electrical-fraction/load profiles,
16 have every ideal amplifier output strictly within the rails;
four full-travel profiles are refused. The 500-point grid
agrees with the earlier finite-ideal oracle to 14.3 fV.
This is a necessary ideal envelope, not a TL07xx headroom
guarantee; the 22 earlier rail refusals and numerical refusal
remain unchanged.

CP793: a separately generated generic four-output affine
model compiles to actual Vult JavaScript and C++ at each of
the 16 supported ±1 V input-box profiles. Each host checks
262,144 output samples across two independently varying
engineering inputs, including all four corners. All 16
profiles meet predeclared 100 nV JS and 2 µV float32 native
comparison limits (worst 32.2 pV and 1.370 µV respectively).
JS repeat and partition replay and native repeat are exact;
out-of-range input and the four refused envelopes are
rejected. The float32 host guard is a distinct reported
precision layer, not a relaxation of CP786's 100 nV
simulator guard. No physical clipping, taper, bandwidth,
plugin ABI or whole-device equivalence is established.

CP794: actual independent ngspice decks at eight novel
DC input pairs per supported profile compare all four
loaded outputs against both compiled hosts and the
mathematical reference (128 cases, 512 unique scalars
per host). At the unchanged respective thresholds,
124/128 pass every check; four independent simulator
and JS comparisons exceed 100 nV (up to 132.73 nV
and 132.71 nV). All 128 native float32 comparisons
meet their separate 2 µV guard (worst 1.096 µV).
No averaging, rounding or threshold changes hide those
four additional refusals. Earlier rail and numerical
refusals remain preserved.

CP795: conditional AC transfer from the original positive
rail filter through the loaded SPREAD divider and all
four ideal output paths (three 10 nF bypasses and one
10 µF bulk capacitor per rail, two 10 Ω feed resistors).
An independent complex reference incorporates the
divider's source conductance, not merely the hypothetical
rail load. Actual ngspice passes all 240 frequency/drive/
control/load combinations at 100 nV/V (worst 8.552 nV/V).
Dropping one positive bypass creates 0.0004982 V/V
error. Negative-rail-only excitation has no signal
transfer in the ideal controlled-source model; this is
not real TL07xx PSRR. The ±12 V bias and full-travel
linearized diagnostic are not proof of headroom or
actual capacitor ESR and quiescent loading.

CP796: separate actual DC test feeds the visible rail RC
network from external ±12 V/±15 V supplies, instead of
silently forcing the post-filter SPREAD rail to that
voltage. Under two hypothetical rail loads (not measured
device current), the 10 Ω series feed, exact loaded pot
and finite-ideal stage equations give 48 eligible cases,
all pass at the unchanged 100 nV limit (91.23 nV worst);
12 necessary internal-rail bound violations are refused.
Relative to an internally forced rail, loaded output
bias changes by up to 119.03 mV; a near-shorted positive
feed mutant differs by 119.93 mV. Prior refusals remain
and no actual fitted TL07xx headroom/current is inferred.

CP797: conditional AC check of the eight visible TL074
signal units and two TL072 units with exact manufacturer
candidate model bytes (TI SLOJ068/SLOJ067 members)
and explicit POLY translation; original native engine
qualification is not claimed. At forced internal ±15 V
nominal and ±12 V extrapolation, all four loads and
two input signals are retained. The unchanged independent
0.1 dB, 2° and 0.001 V/V null criteria pass 152/252
frequency/profile cases, 1,616/2,016 individual observations,
including all 616 nulls. One hundred cases remain refused,
76/126 pass at each rail. Lossless paired receipt holds
every observation. Actual source rail network, fitted
chips/taper, nonlinear limits, and physical hardware
are not established.
