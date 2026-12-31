# Super Synthesis SVFs revision 3: exact source intake

[Author's pinned module](https://github.com/supersynthesis/eurorack/tree/95bfdeef4712208439dd99124231f5c0bdf0751f/Production%20Modules/SVFs),
by Chris McDowell. Both README files declare CC0 for the author
project and identify two DC-coupled state-variable filters.

## Checkpoint 603

[Diagnostic](../../scripts/check_super_svfs_intake.py) and
[receipt](../../database/source-revision-audits/super-svfs-intake-603.json)
bind nine exact original assets by SHA-256 and Git blob identity.
The four-page author vector PDF was visually inspected; native
authoritative DipTrace pin/net export remains unavailable.
Actual local HTTP graph/convert refuse the exact .dch with 415,
and PDF graph/convert refuse 422. All four PDF review endpoints
return needs_review; vector object counts 1366/978/481/481.
No automatic source-graph, filter model, playable DSP,
physical chip installation or electrical equivalence is certified.

## Checkpoint 604: original manufacturing identities and outline

[Diagnostic](../../scripts/check_super_svfs_manufacturing.py)
and [receipt](../../database/source-revision-audits/super-svfs-manufacturing-604.json)
compare all 111 original BOM and placement designators, no
missing or duplicate identities, 91 bottom and 20 top.
All centroids are inside the original named GKO outline
(x≈0.5–60 mm, y=0–101.6 mm). Twelve Gerber archive entries
pass CRC, with seven through-drill tool diameters. Renamed
and duplicated placement controls are refused. The generalized
archive checker reproduces the entire historical SCANNER
CP593 receipt byte-for-byte. This is manufacturing identity and
bounding geometry, not pad-pin or actual copper continuity.

## Checkpoint 605: visible dual-filter path and unresolved U6 identity

[Diagnostic](../../scripts/check_super_svfs_visual_boundary.py)
and [receipt](../../database/source-revision-audits/super-svfs-visual-boundary-605.json)
record only visible unit/port labels from the exact author
PDF. Channel A signal path U5.2→U5.1→U3.1→U5.4→U3.2→U5.3,
channel B U6.3→U6.4→U3.4→U6.1→U3.3→U6.2. Visible raw
HP/BP/LP outputs connect through 1 kΩ, each VCA input
has 30 kΩ∥10 pF and a 510 Ω/560 pF series shunt; each
integrator has 220 pF feedback. Actual resistor/capacitor
designators and numbered pin labels not printed are not invented.

The original BOM gives U1/U4/U5 TL074PW, U2 TL072D and U3
**V2164**, but the author PDF shows U6 four signal units and
power section with no matching BOM U6. Native symbol/assembly
revision mapping is not established; no renumbering or
V2164→SSI2164 substitution. Both modified BOM controls refuse.
The original U3.MODE visual unconnected label is recorded,
not a proven operating mode. No source repair, native graph,
device law, DSP or physical equivalence claim.

## Checkpoint 616: primary V2164 family data, no chip substitution

[Diagnostic](../../scripts/check_super_svfs_v2164.py) and
[receipt](../../database/source-revision-audits/super-svfs-v2164-616.json)
bind the [official Coolaudio product document](https://www.coolaudio.com/en/products/V2164M)
and exact manufacturer [V2164D/M PDF](https://cdn-media.empowertribe.com/de4869ca66144b87a4a6fe4c93882c9a/Datasheet_CA_V2164D-M.pdf)
version 2.0 by SHA-256. All 16 manufacturer pin roles are read
from the text table; a wrong role refuses. The BOM says only
V2164 without the installed manufacturer's exact suffix.
Physical source pin numbers remain unshown; no SSI2164
or other die/model is substituted.

Nominal control scale −33 mV/dB after the stated 60 s warm-up,
5 kΩ control impedance, −100…+20 dB range and ±0.1 V output
compliance provide conditional limits, not a measured chip law.
The primary application uses 500 Ω/560 pF stabilization;
the source visibly specifies 510 Ω/560 pF, retained unchanged.
Manufacturer open MODE denotes class AB; the original PDF
shows MODE unconnected, not actual installed bias. Manufacturer
electrical table default ±15 V differs from source ±12 V.
No chip simulation, native pin pairing or physical claim.

## Checkpoint 617: visible VCA input passive compensation

[Diagnostic](../../scripts/check_super_svfs_vca_input.py) and
[receipt](../../database/source-revision-audits/super-svfs-vca-input-617.json)
retain 30 kΩ∥10 pF into the signal current input and the
original 510 Ω/560 pF series shunt. Four explicitly imposed
signal-port resistances (100 Ω…100 kΩ) and nine frequencies
yield 36/36 native passive AC cases matching independent
complex impedance relations (maximum 7.11e−15 V).
Replacing the source 510 Ω with the manufacturer example
500 Ω differs by 0.2131 mV in the selected control case.
The manufacturer 5 kΩ specification is for the **control**
port and is not assumed to be the actual signal input
impedance. No numbered pin, actual chip nonlinearity,
filter dynamics or physical equivalence inferred.

## Checkpoint 618: isolated integrator DC response refusal

[Diagnostic](../../scripts/check_super_svfs_integrator_bias.py)
and [receipt](../../database/source-revision-audits/super-svfs-integrator-bias-618.json)
retain the visible original 220 pF feedback capacitor on
the integrator with no added DC feedback resistor. For
forced ±100 nA and zero signal output current, the
actual translated TL074-family isolated operating point
is outside the ±8 V linear interval in all three cases
(amplifier near ±10.477 V; one summing-node numerical
result is wildly outside physical rails). This is a
diagnostic model refusal, not a physical circuit prediction.
There is no finite independent isolated DC gain target.
A deliberately separate hypothetical 1 MΩ feedback
return centers the three test cases within 0.054 mV
of the independent current/resistance reference.
The real complete filter loop may provide DC feedback;
neither that loop nor actual TL074PW/V2164 behavior has
been qualified. The hypothetical resistor is not a source
repair and is never used as the original circuit.

## Checkpoint 619: conditional channel A input inverter

[Diagnostic](../../scripts/check_super_svfs_input_inverter.py)
and [receipt](../../database/source-revision-audits/super-svfs-input-inverter-619.json)
retain the visibly reviewed U5.2 unity inverting input stage:
100 kΩ input, 100 kΩ feedback and 100 kΩ connection to the
next summing node, whose potential is explicitly imposed.
Actual translated TL074-family DC passes 15/15 (max 70.1 µV).
For the AC diagnostic, four load boundaries and nine
frequencies give 32/36 passes at 0.1 dB/2°; the four 60 kHz
phase observations refuse (worst 2.031°). Doubling the
feedback resistor changes the DC comparison by 1.9999 V.
Channel B U6 remains absent from the BOM and is not assigned
a grade or substitute. No actual installed U5 TL074PW
or complete next-stage response is qualified.

## Checkpoint 620: conditional channel A precision clamp and gain range

[Diagnostic](../../scripts/check_super_svfs_control_boundary.py)
and [receipt](../../database/source-revision-audits/super-svfs-control-boundary-620.json)
retain the original visibly reviewed 100 kΩ inverter/transfer,
30 kΩ control feedback, D6 and D8 clamp routes. Two
currents into the virtual summing ports are explicitly forced
from −60/0/+60 µA. D6/D8 states and a 0.65 V diagnostic drop
are imposed, not an actual 1N4148WS model. Two identical
control-port resistance alternatives per case are 2/5/10 kΩ.
Translated TL074-family DC matches independent KCL in all
27 cases (max 41.5 µV), but three 3.6 V control conditions
are outside the manufacturer nominal −100…+20 dB interval
(−109.09 dB extrapolation refused). Combined qualification
24/27; doubling the original 30 kΩ changes the comparison
by 1.8 V. Actual diode I–V, control input loading, V2164
law/temperature and assembled filter remain unqualified.

## Checkpoint 621: separate conditional linear full channel-A loop

[Diagnostic](../../scripts/check_super_svfs_fixed_ideal_loop.py)
and [receipt](../../database/source-revision-audits/super-svfs-fixed-ideal-loop-621.json)
connect the visible HP/BP/LP loop, input inversion, 30 kΩ∥10 pF
VCA feeds, 510 Ω/560 pF shunts, 220 pF integrators, 1 MΩ/100 kΩ
feedback paths, 10 kΩ resonance wiper return and 1 kΩ jack
series resistors. VCA current gains are explicitly fixed at
−40/−20/0 dB with ideal signal-input virtual ground; the
resonance 100 kΩ total is a conditional repeated-BOM value,
not a native reference assignment. The two 4.7 V zeners are
assumed open for this separate linear diagnostic; op-amps
are ideal finite gain 1e9, not physical macros, and each jack
has an explicit 100 kΩ load.

An independent closed-form two-stage transfer and analytic
poles agree with all 135 frequency cases (six probes each;
maximum 6.35e−8 V). Twelve of 15 gain/resonance cases are
stable within the conditional model; all three zero-resonance
electrical-fraction cases are unstable and refused even though
the formal AC algebra matches. Doubling the first 10 pF
capacitance changes the comparison by 0.464 mV.
This is not a real oscillation prediction, device law, actual
closed-loop circuit equivalence or playable DSP. Native
numbered pins, installed parts and U6 discrepancy remain open.

## Checkpoint 622: translated amplifier loop, conditional AC limits

[Diagnostic](../../scripts/check_super_svfs_fixed_translated_loop.py)
and [receipt](../../database/source-revision-audits/super-svfs-fixed-translated-loop-622.json)
retain the CP621 ideal fixed-current-gain VCA, conditional
resonance and open-zener boundaries, but replace the four
ideal op-amps with separate translated TL074-family units.
The complete conditional loop's native DC operating points
are all within the scoped ±8 V and ±0.1 V output-compliance
guards (max 0.2644 mV in these probes), unlike the isolated
unanchored integrator diagnostic. This does not prove actual
hardware bias. The three original ideal unstable cases
remain excluded from AC comparison.

12 remaining conditions × 9 frequencies × 6 outputs =
648 complex measurements. At unchanged 0.1 dB/2° against
independent ideal relations and 10 mV explicit small-signal
bounds, 456 pass and 192 refuse: 48 at 20 kHz,
72 at 40 kHz, 72 at 60 kHz. Worst 0.3365 dB/8.007°;
none fail the separate output amplitude/compliance estimate
for the declared stimulus. **No whole condition passes all
frequency observations**. Real stability, actual V2164
current law and TL074PW device, and zener nonlinear behavior
are not qualified; no full circuit or DSP promotion.

## Checkpoint 623: conditional pulse transient against analytic poles

[Diagnostic](../../scripts/check_super_svfs_fixed_loop_transient.py)
and [receipt](../../database/source-revision-audits/super-svfs-fixed-loop-transient-623.json)
exercise a 10 mV finite-ramp pulse, 100 µs rise/fall,
50 ms duration, 96 kHz independent scoring on nine of
the stable conditional gain/RES settings. Both native
ideal-opamp and translated TL074-family versions preserve
the original ideal VCA and open-zener boundaries. The
independent closed-form pulse uses the prior analytic poles;
actual observed baseline is subtracted explicitly.

18/18 conditional traces pass their predeclared separate
absolute error limits (ideal 0.1 mV, translated 1 mV);
4,800 frames × three probes per trace, worst ideal 7.653 µV,
translated 68.04 µV. The longest selected residual is 27.21 µV
at the terminal grid point. Zero RES ideal unstable settings
are still excluded, and the CP622 AC phase/gain refusals
remain; a limited pulse is not a general stability proof.
Actual nonlinear V2164, zener behavior and physical filter
remain unqualified.

## Checkpoint 624: original visible panel CV currents

[Diagnostic](../../scripts/check_super_svfs_panel_cv.py) and
[receipt](../../database/source-revision-audits/super-svfs-panel-cv-624.json)
retain the direct CV 1 kΩ+150 kΩ series, attenuating CV
51 kΩ to the wiper between CV+/CV− summing nodes,
frequency pot from GND to 1 kΩ/REF−10 and 75 kΩ wiper
output to CV+. The repeated 100 kΩ BOM pot value is
explicitly conditional; no native physical reference
mapping, angular law or 0.1% resistor tolerance is inferred.
Both summing voltages are imposed at ideal ground and
the −10 V reference is imposed, not generated.

Seven direct/attenuated CV pairs and two sets of three
electrical fractions give 63/63 native passive DC cases
(252 voltage/current observations), maximum selected-unit
error 1.78e−15. Replacing 150 kΩ by 75 kΩ changes
the comparison by 32.68 µA. No actual negative LM4040
reference, summing-node behavior, or installed control
hardware is qualified.

## Checkpoint 625: joint panel and conditional precision-control boundary

[Diagnostic](../../scripts/check_super_svfs_panel_control_joint.py)
and [receipt](../../database/source-revision-audits/super-svfs-panel-control-joint-625.json)
join the original visible panel network to the translated
TL074-family channel A clamp, removing the artificial summing
voltage sources and forced D6/D8 input currents used in the
separate component diagnostics. The −10 V reference, both
nominal 5 kΩ control loads, D6/D8 branch state and diagnostic
drop remain explicitly imposed. All 63 cases have numeric
error below 0.249 mV versus independent panel plus clamp KCL.
The ±8 V ideal interval refuses 12 cases; the nominal
V2164 −100…+20 dB gain range refuses 18 (five overlap).
51 conditional amplifier-boundary and 38 combined passes.
No actual reference, diode law, V2164 control behavior,
resonance angle or fitted physical response is qualified.

## Checkpoint 626: negative-reference conditional current budget

[Diagnostic](../../scripts/check_super_svfs_negative_reference.py)
and [receipt](../../database/source-revision-audits/super-svfs-negative-reference-626.json)
retain the source's 150 Ω resistor between negative rail
and LM4040-10V reference plus both conditional frequency
pot branches. The original BOM does not specify manufacturer
or grade. The previously archived exact [TI LM4040 candidate
family document](https://www.ti.com/lit/ds/symlink/lm4040.pdf),
SLOS456Q, supplies a conservative 135 µA industrial full-range
10 V D-grade minimum and 15 mA maximum for this diagnostic;
it is not assumed to be the installed part.

Impose post-protection rail −10…−13 V, reference magnitude
9.9/10/10.1 V and four pairs of electrical pot fractions.
All 60 native current/voltage observations agree with the
independent budget; only 33 lie inside the candidate's
current interval. 27 refusals are preserved (all 12 at −13 V,
and low-headroom conditions at −10/−10.05 V).
Doubling the 150 Ω changes current by 6.667 mA. The reference
is forced, not regulated by a real device; actual rail diode
drops, temperature, dynamic impedance, reference and
installed pot behavior remain unqualified.
