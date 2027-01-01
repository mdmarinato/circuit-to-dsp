# BMC115 Resonance Loop VCF

[Original author page](https://www.bartonmusicalcircuits.com/resloop/index.html)
and [six-page documentation](https://www.bartonmusicalcircuits.com/resloop/documentation.pdf)
describe a four-pole diode ladder derived from BMC080, internal
resonance and an external loop with selectable inversion.
Page 3 drawing uses a 120 kΩ input coupling resistor while the
same paragraph also calls it 100 kΩ. The drawing includes
2.2 kΩ bias return and 100 pF feedback capacitor, neither listed
in the provided BOM. Preserve these discrepancies, not assumed
installed values. Source graph/convert refuse the raster (HTTP 422).
Complete PCB contacts, fitted semiconductor behavior and actual
closed-loop stability remain unqualified. No author art/audio is
redistributed.

[Source intake receipt](../../database/source-revision-audits/bmc115-intake-1063.json).

### CP1064 — visual connectivity roles and parent differences

The original BMC115 drawing has 29 resistors, 14 capacitors,
14 ladder diodes, four LED feedback junctions, 14 numbered
quad amplifier pins, five three-contact pot tracks and one
trim role. The p4–5 BOM omits the 2.2 kΩ bias return and
100 pF feedback capacitor; the drawing names three A100K
and two B100K tracks, while the BOM gives two and three.
The prose places a 1 kΩ shunt at the control sum; the drawing
instead shows 1 kΩ at the PNP collector to ground. Keep the
two locations distinct. The BMC080 parent uses four 100 nF
cross capacitors and differential gain 47, versus BMC115
10 nF and gain 100. The parent DSP is therefore not a drop-in
substitute. SA/SB/SC are visible switch roles, not measured
physical contacts.
[Receipt](../../database/source-revision-audits/bmc115-visible-roles-1064.json).

### CP1065 — source-specific four-capacitor linearized ladder

The four 10 nF cross capacitors are modeled with all fourteen
separate, imposed positive incremental diode resistances.
The independent nodal solution matches all 320 complex AC
comparisons (worst 3e-15 V/V). The 100 nF BMC080 parent
substitution differs by 0.56452 V/V at the test point, and
omitting the fourth capacitor differs by 0.080969 V/V.
The source-specific response matches the parent's one-tenth
frequency response only under the same imposed resistance
and loads: the actual bias current, transistors, active
readout and closed-loop stability remain unqualified.
[Receipt](../../database/source-revision-audits/bmc115-linearized-ladder-1065.json).

### CP1066 — cutoff-sum topology discrepancy

The source prose describes a 1 kΩ control-sum return but the
literal drawing places the 1 kΩ resistor at the PNP collector.
A passive isolated sum with three loaded pot wipers and imposed
signed base injection is compared under both topologies.
All 108/108 independent DC cases agree with their separate
equations (worst 3.56 fV). The two sum voltages differ by as
much as 7.95013 V. This is a conditional source difference,
not proof of the actual PNP state. Neither alternative is
promoted as the installed circuit.
[Receipt](../../database/source-revision-audits/bmc115-cutoff-boundary-1066.json).

### CP1067 — source-specific coupled readout and two output loads

The 10 kΩ / 1 MΩ differential amplifier is tested separately
from the ladder: both 10 µF input couplings, independent
1 kΩ OUT and RS terminal resistors, and loaded IRES track with
the drawn 220 Ω fixed floor. All 864 independent complex
small-signal comparisons pass (worst 26.53 nV/V). Substitution
of the parent 470 kΩ gain pair gives a 105.9997 V/V error at
the test point. This is normalized gain, not physical output
swing. The imposed ideal amplifier and receiver are not fitted
TL084 impedance, bandwidth or actual loop behavior.
[Receipt](../../database/source-revision-audits/bmc115-readout-1067.json).

### CP1068 — source switch and drawn 100 pF feedback capacitor

With forced open-loop internal/external drives, the loaded
IRES/XRES tracks, −1 first stage and −2.2 second stage are
verified with the drawn 100 pF feedback capacitor and
39 kΩ/10 µF return path under two imposed base loads.
All 768 complex small-signal comparisons pass (worst
0.282 µV/V). External SA/SC routes invert relative to each
other; internal remains unchanged. The disconnected test
is not an asserted physical center-off toggle state.
Omission of the 100 pF capacitor changes the result by
2.16488 V/V at 40 kHz, so the BOM omission is material.
LED conduction and closed-loop stability are not established.
[Receipt](../../database/source-revision-audits/bmc115-resonance-switch-1068.json).

### CP1069 — conditional LED feedback direction and ceiling

The open-loop two-stage return has two opposed series pairs
of LEDs across the drawn 220 kΩ second-stage feedback.
The author permits different LED colors. Two explicitly
generic threshold/slope laws are compared with independent
finite-gain SPICE DC measurements. All 90/90 pass (worst
0.300 µV); 36 cases conduct under the imposed laws. Neither
generic clamp is a fitted red-LED current law or a measured
oscillation-limiting ceiling.
[Receipt](../../database/source-revision-audits/bmc115-led-feedback-1069.json).

### CP1070 — both coupling branches and shared bias boundary

The drawn 120 kΩ signal feed and prose 100 kΩ alternative,
39 kΩ return, two 10 µF coupling capacitors, 10 kΩ/470 Ω
bias arms and shared 2.2 kΩ/10 µF return are evaluated with
imposed base loads. Independent complex AC solutions agree
in 128/128 cases. The input-feed alternatives differ by
up to 0.002947 V/V, and omitting the 2.2 kΩ drawing-only
return yields 0.020743 V/V error at the test point.
Actual transistor input impedance and DC bias are not
certified.
[Receipt](../../database/source-revision-audits/bmc115-input-boundary-1070.json).

### CP1071 — board artwork corroborates drawing-only labels

The page-5 overview visibly labels 120 kΩ, 2.2 kΩ, 100 pF
and the fixed 220 Ω resistor. It also labels IN_LEV/IRES/XRES
A100K and CUTOFF/FCV B100K, corroborating the drawing rather
than the BOM counts. The nine pad labels agree with page-6
wiring roles (five signal jack tips, 0V ground, and SA/SB/SC).
TL084P artwork is compatible with the generic TL084 BOM,
not proof of a fitted manufacturer or grade. The artwork is
not a native connectivity file, and no physical installed
values or continuity are inferred.
[Receipt](../../database/source-revision-audits/bmc115-board-roles-1071.json).

### CP1072 — joined incremental ladder and readout load

The two ladder top taps now connect directly to the source
coupling capacitors and finite-gain differential readout
rather than hypothetical resistive loads. Independent nodal
stamping includes both active input currents; OUT, RS and
the loaded IRES wiper remain distinct. All 320 complex
comparisons at thirteen nodes pass (worst 8.87 nV/V).
The collector drives and diode resistances are imposed;
the return feedback path stays open, so actual bias,
nonlinear behavior and stability remain unqualified.
[Receipt](../../database/source-revision-audits/bmc115-joined-readout-1072.json).

### CP1074 — source diode columns with bounded candidate graph

The two seven-diode columns use the previously pinned
family-typical 1N4148 forward graph, independently of the
actual fitted diodes. The BMC115 deck retains its own
four 10 nF cross-capacitors. A new set of imposed signed
collector current pairs has 36/81 cases inside the graph
domain; all 36 pass both voltage and current comparisons.
The remaining 45 are refused rather than extrapolated.
This does not qualify the actual BJT bias states, reverse
current or diode capacitance.
[Receipt](../../database/source-revision-audits/bmc115-diode-columns-1074.json).

### CP1075 — source rail filter values

The BMC115 source shows a 10 Ω series resistor, 10 µF bulk
capacitor and one 10 nF bypass per rail. All 108 independent
complex AC comparisons under two imposed rail magnitudes,
three load conditions and independent rail ripple pass.
No parent bypass variant is substituted. Device load current,
ESR, common-ground coupling and PCB continuity remain
unqualified.
[Receipt](../../database/source-revision-audits/bmc115-rail-rc-1075.json).

### CP1076 — necessary source current budgets

The literal 22 kΩ sink-base feed, 1 kΩ tail link and 1 kΩ
PNP collector return are compared under imposed node voltages.
All 162/162 independent resistor-current tests pass. Eighty-one
are outside the two-column forward graph sum interval if the
tail equals that sum; 54 have feed current below forced PNP
collector current, a necessary forward-current refusal under
the assumed junction current directions. The source-specific
22 kΩ feed is not the parent's 10 kΩ. Neither condition
establishes actual base currents, tail equality or installed
transistor bias.
[Receipt](../../database/source-revision-audits/bmc115-current-budget-1076.json).

### CP1077 — separate candidate BJT numbering and gain boundary

Map the original four source symbol roles to the previously
pinned onsemi 2N3904/2N3906 TO-92 candidate pin table (E/B/C
at 1/2/3). The source PNP collector is the 1 kΩ return
node, distinct from its base control sum. The candidate
minimum gain test is specified at 100 µA, VCE magnitude
1 V and 25 °C, whereas the previously bounded individual
diode graph starts at 1 µA. Do not extend the candidate
gain below that condition or claim the actual fitted
footprint matches the candidate numbering.
[Receipt](../../database/source-revision-audits/bmc115-bjt-candidates-1077.json).

### CP1078 — exact manufacturer quad candidate and GBW revisions

[TI TL084 family](https://www.ti.com/lit/ds/symlink/tl084.pdf),
SLOS081O, provides all fourteen numbered quad roles and
current CN/IN PDIP-N orderables. The source artwork says
TL084P, not a verified installed TI orderable. Current
PDIP typical GBW is 5.25 MHz; revision history explicitly
records the former 3 MHz figure for that class. Under an
ideal single-pole assumption and noise gain 101, these
would suggest 29.70 kHz versus 51.98 kHz bandwidth, not
guaranteed original-device performance. The documented
no-load current condition is ±15 V, not source ±12 V.
Keep the candidate histories separate.
[Receipt](../../database/source-revision-audits/bmc115-tl084-candidate-1078.json).

### CP1079 — conditional candidate readout bandwidth contrast

Use two explicitly assumed single-pole amplifier responses
with DC open-loop gain 200,000 and the separate 3 MHz and
5.25 MHz typical GBW values from the candidate history.
The finite-pole decks and independent complex reference
agree in all 192 cases (worst 26 pV/V). At 20 kHz, the
normalized differential raw gain changes by 44.65 V/V
between the two assumptions. This is neither a fitted
vendor macromodel nor a guarantee of source module
frequency response or stability.
[Receipt](../../database/source-revision-audits/bmc115-readout-bandwidth-1079.json).
