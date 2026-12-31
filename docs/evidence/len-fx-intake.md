# Len Popp digital effects (Accu-Bell ABE-01) source intake

## Pinned original source (checkpoint 549)

The [original FX module](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/FX)
is pinned to the existing catalog's Len Popp source revision.
The item README licenses the module design CC BY 4.0, specifies
KiCad 6.0.8, and identifies the external **Accu-Bell Effector
ABE-01**, not an inferred DSP chip or algorithm. It describes
chorus and reverb as stereo and echo as mono delivered on both
outputs. The original author also notes a mechanical right-angle
socket fit problem and an alternative vertical arrangement.
Seven unmodified original assets are verified by Git blob SHA-1
and SHA-256; no original CAD, artwork, or external algorithms
are redistributed.

The [intake diagnostic](../../scripts/check_len_fx_intake.py)
and [receipt](../../database/source-revision-audits/len-fx-intake-549.json)
export the original reachable two-sheet schematic with KiCad 10.0.8:
66 components, 42 nets, 206 numbered contacts, all 206 unit-declared
contacts represented. Six pinless inventory items are explicitly
recorded; A2/H1/H3/H5 are board-excluded. Strict native schematic
and board comparison both refuse missing or duplicate declared
unit pins. The board has two anonymous NPTH and eight anonymous
plated pads, not assumed electrical contacts.

A1 has thirteen exactly declared terminals: one input, five
controls, VPOT, two differential output pairs, +8 V and ground.
The original reviewed assets contain no internal ABE-01 DSP
implementation. No chorus/echo/reverb algorithm is invented;
the whole circuit is registered **blocked**, pending independent
board/connectors, original module documentation/internal implementation
or actual physical reference, analog path and digital fidelity evidence.

## Exact common board pad and socket declarations (checkpoint 550)

[Diagnostic](../../scripts/check_len_fx_board_partition.py) and
[receipt](../../database/source-revision-audits/len-fx-board-partition-550.json).
The original board contains 43 net codes including zero, 66
footprints, two anonymous NPTH, eight anonymous plated pads, and
193 unique numbered contacts. All 193 common contacts form an exact
bijection across all 42 source groups; 155 literal same-net labels
and 38 renamed contacts, with zero common component-value differences.
The sole missing numbered schematic pads are the thirteen external
A1 declarations: the placement footprint explicitly has no pads.
All thirteen same-numbered A1→J9 socket contacts carry the same
literal source and board net, including +8 V on 13 and GND on 12.
The two header net swap, missing socket pin, and invented A1 pad
mutations are each refused. This is exact board pad metadata, not
actual external mating, copper, mechanical fit, internal DSP
implementation or physical fidelity. Default strict gate remains
unchanged.

## Original DRC and parity observations (checkpoint 551)

[Diagnostic](../../scripts/check_len_fx_drc.py) and
[receipt](../../database/source-revision-audits/len-fx-drc-551.json).
The unmodified original source and same-revision project/board run
KiCad 10.0.8's native DRC with schematic parity. Exit 5; 76 general
warnings (66 footprint-library and 10 silk-edge clearance), 15
unconnected errors, and 115 parity warnings (4 extra footprints,
60 symbol-field mismatches, 51 net conflicts). The 15 unconnected
reports name distinct same-net labels, including ABE controls,
audio input, ground, dry/wet mixer nodes and both outputs.
All existing ignored checks are enumerated in the receipt, not
changed. Their attribution to actual header endpoints requires
independent evidence; no DRC waiver, copper certification, or
physical claim follows from CP550's common pad-label bijection.

## Board-outline and parity attribution (checkpoint 552)

[Diagnostic](../../scripts/check_len_fx_drc_attribution.py) and
[receipt](../../database/source-revision-audits/len-fx-drc-attribution-552.json).
The original two board outlines and same-number declarations give
nine J4/J6 and six J5/J7 candidate stack contacts. Fourteen of
the fifteen unconnected DRC reports have exact same-net anchors
in opposite outlines, matching those candidate mating labels.
GND's two zone anchors fall outside the outline bounds and are
explicitly unresolved. Two repeat DRC runs have the same semantic
label/region multiset, although representative anchors vary.
All 51 net parity warnings have exact subjects: 38 literal label
renames on common contacts and thirteen missing A1 footprint pins
from the source declaration. The 60 fields are Datasheet fields;
four other warnings are the four original artwork footprints.
No report is suppressed or waived, no copper connectivity assumed,
and no physical mating is certified.

## Literal full electrical contact ledger and two blocked boundaries (checkpoint 553)

[Diagnostic](../../scripts/check_len_fx_topology.py) and
[receipt](../../database/source-revision-audits/len-fx-topology-553.json)
conserve all 66 literal component references and 206 numbered
source contacts. They verify the ABE socket, input TL072 stage,
dual mix pot, two TL074 wet/output stages, controls, power,
all header pairs and the original input-normal handling.

Two details must not be "corrected" by intuition. U1's schematic
and BOM value are LM7808_TO220, its output net is +8V, and its BOM
description mentions 8 V; both source schematic MPN and BOM
MPN instead say MC7805ACTG. This documentary ambiguity needs primary
part evidence and installed-hardware verification.

For each wet stage, R11/R13 2.2 kΩ shunt the external positive
output port to ground; R12/R14 2.2 kΩ go from the external negative
output port to the TL074 output, **not** directly to its inverting
input. R7–R10 are 10 kΩ inputs, and C12/C14 470 pF are the direct
feedback elements. With an ideal forced external negative voltage
there is no direct resistive DC negative-feedback path; actual
ABE output impedance/internal behavior is unspecified. Therefore
no ordinary differential-amplifier topology is silently substituted.
Wrong feedback, wrong positive shunt, wrong socket supply and
wrong input-normal mutations are refused.

## Primary regulator orderable identity conflict (checkpoint 554)

[Diagnostic](../../scripts/check_len_fx_regulator_evidence.py) and
[receipt](../../database/source-revision-audits/len-fx-regulator-evidence-554.json).
The original U1 LM7808_TO220 value / +8V net / 8 V BOM description
and exact MC7805ACTG orderable MPN remain unchanged. The current
primary [onsemi MC7800 datasheet](https://www.onsemi.com/pdf/datasheet/mc7800-d.pdf)
was downloaded and pinned by SHA-256
6d85d38e973bf5d79aa51e70a87c458864c5b83336e19776d63f58083c3ebe5d.
Its orderable-device table independently identifies MC7805ACTG
as nominal 5.0 V and, for comparison only, MC7808CTG as nominal
8.0 V. The documentary discrepancy is 3 V; no part is substituted
or claimed to be installed.

The original linked [ABE-01 PDF](https://www.tubesandmore.com/sites/default/files/associated_files/p-r-abe.pdf)
returned HTTP 403 on direct download, not the document; no bypass
was attempted. The distributor's [product description](https://ftp.amplifiedparts.com/products/dsp-module-abe-accu-bell-effector-3-adjustable-effects)
states a 5.5–9.5 V supply range, placing 5 V nominal below the
advertised minimum, but this is not primary module qualification.
Installed regulator identity, actual supply, load response, and
internal DSP cannot be inferred. The original source stays blocked.

## Wet-stage DC dependency on external output impedance (checkpoint 555)

[Diagnostic](../../scripts/check_len_fx_wet_dc.py) and
[receipt](../../database/source-revision-audits/len-fx-wet-dc-555.json).
Both original wet channels have the same audited literal passive
topology; one is isolated with the existing translated TI TL074.301
single-channel macro, forced ±12 V rails and a declared 100 kΩ wet
load. An explicit external Thevenin driver resistance on each
port is swept at 0, 10, 100, 1000 and 10000 Ω, **not** asserted to
be any real ABE-01 port. The positive shunt and negative-port
feedback resistor are kept exactly as drawn, and their 470 pF
capacitors remain.

With an ideal zero-ohm forced port there is no direct DC feedback:
all five stimuli refused, including an observed modeled wet output
of +2.208 V with both forced inputs zero, and approximately
±10.449 V with opposed ±100 mV inputs. This is a conditional
translated model result, not proof of actual hardware saturation.
A nonzero port resistance creates a conditional feedback path.
An independent ideal nodal equation predicts differing closed-loop
gain with that resistance. Three 10 Ω cases requesting outputs
outside the declared ±8 V linear interval remain refused; 17/25
cases inside that interval agree within 50 mV (maximum approved
error <3 mV). Actual output impedance, real chip operation and
internal DSP are not qualified. No invented negative-feedback
resistor, replacement or physical claim.

## Conditional wet-stage AC and common-mode refusals (checkpoint 556)

[Diagnostic](../../scripts/check_len_fx_wet_ac.py) and
[receipt](../../database/source-revision-audits/len-fx-wet-ac-556.json).
Keep the exact wet network and translated TI TL074 macro. Zero
external Thevenin resistance remains excluded before AC because of
CP555's DC-feedback boundary. At four declared finite resistance
cases (10–10000 Ω), apply four independent small-signal port drives
(positive, negative, opposite, common mode) at nine frequencies from
20 Hz to 60 kHz. Compare the complex wet output to an independent
five-node ideal nodal system; 108/108 nonzero targets pass the
unchanged 0.1 dB/2° limits (worst 0.09059 dB and 1.176°).
Only 11/36 common-mode zero targets pass the separately declared
1 µV absolute limit: 25 refusals remain, largest actual residual
58.53 µV. Moving R12/R14 directly to the op-amp inversion node
would change a conditional 1 kHz differential response by 0.35136 V,
so such a conventionalized topology is detectable and not assumed.
Neither the forced port resistance nor the measured response is
the original Accu-Bell DSP or its actual common-mode rejection.

## Original input attenuator and dry buffer (checkpoint 557)

[Diagnostic](../../scripts/check_len_fx_input_ac.py) and
[receipt](../../database/source-revision-audits/len-fx-input-ac-557.json)
isolate the exact TL072 input, R6 100 kΩ/R5 20 kΩ with C8 5.6 pF
feedback, unity dry buffer and two source coupling capacitors C9/C10
10 µF. The ABE input and dry pot are replaced only at the explicit
diagnostic boundary by separately selected 10 kΩ, 100 kΩ and 1 MΩ
loads, not asserted to be their actual impedances or DC biases.
The pinned TI TL072.301 unmodified invocation was refused; the
documented translated macro executes with ±12 V forced rails.
Nine load pairs, nine frequencies and three outputs yield
243 complex observations; 234 pass fixed 0.1 dB/2° limits, all
nine 60 kHz dry-output phase cases refuse (max 2.236°).
Maximum gain deviation 0.001722 dB. No changes to the source, no
ABE input-bias or actual dual-gang load claim, no internal DSP or
physical fidelity.

## Conditional original dual-gang mix and output transfer (checkpoint 558)

[Diagnostic](../../scripts/check_len_fx_mix_ideal.py) and
[receipt](../../database/source-revision-audits/len-fx-mix-ideal-558.json)
bind the exact RV4 dual 100 kΩ LIN gang, 20 kΩ input resistors,
100 kΩ/5.6 pF amplifier feedback, 10 µF output coupling,
100 kΩ cap discharge/load and 270 Ω series outputs. The two
wet inputs and shared dry input are deliberately forced by ideal
zero-impedance sources, not solved from unresolved ABE output
or actual dry buffer impedance. Five matched fixed-resistance
fractions, including explicit ideal endpoint shorts, do not certify
real shaft angle, taper tolerance or channel tracking. Three output
loads and three one-hot port drives, nine frequencies and four
wiper/line probes produce 1620/1620 actual ngspice complex
observations within 10⁻⁶ of independent loaded-wiper and transfer
equations; maximum 3.0×10⁻⁸. Doubling the second 20 kΩ input
resistor changes one response by 0.34096. No actual TL074 package,
external module, physical pot or complete effect is qualified.

## Actual translated dual mix output (checkpoint 559)

[Diagnostic](../../scripts/check_len_fx_mix_tl074.py) and
[receipt](../../database/source-revision-audits/len-fx-mix-tl074-559.json)
repeat the exact CP558 conditional matched-gang, forced-port and
loaded output cases with separate pinned TI TL074.301 single-channel
macromodel instances at ±12 V. Original untranslated invocation
was refused; the established translated model executes.
All 756 independent zero-target lane observations pass the 1 µV
limit; 728/864 nonzero targets pass 0.1 dB/2° across wipers and
outputs, leaving 136 original-limit refusals: four at 20 kHz,
48 at 40 kHz, 84 at 60 kHz. Largest gain/phase errors 0.190 dB
and 5.766°. No threshold changes, no claim of exact package or
real matched-gang performance, actual wet/dry source impedance,
whole effect or physical fidelity.

## Conditional passive ABE control network (checkpoint 560)

[Diagnostic](../../scripts/check_len_fx_controls.py) and
[receipt](../../database/source-revision-audits/len-fx-controls-560.json)
retain original SW1 selecting R1 4.7 kΩ or R2 47 kΩ with R3
47 kΩ to GND, and the three independent 100 kΩ control pots.
Force a declared VPOT stimulus (1 or 3 V), independent 100 kΩ,
1 MΩ or 10 MΩ control loads and four sets of electrical resistance
fractions, not a claimed ABE reference voltage, actual input
impedance or shaft angle. Across 48 cases, all 240 native
node-voltage/supply-current observations agree with independent KCL
within 10⁻⁹ (maximum 6.67×10⁻¹⁶); wrongly replacing R1 by 47 kΩ
changes one case by 1.40094. No mode threshold, program identity,
switch transition, VPOT output impedance or physical behavior is
inferred.

## Conditional tap/LED alternatives (checkpoint 561)

[Diagnostic](../../scripts/check_len_fx_tap_boundary.py) and
[receipt](../../database/source-revision-audits/len-fx-tap-boundary-561.json).
The original BOM specifies D1 1N4148-T50R but explicitly permits
a jumper for a blue/white LED, while naming SW2 D6RLBUF1 LFS.
The [primary C&K D6 series ordering documentation](https://www.littelfuse.com/assetdocs/littelfuse-ck-pushbutton-d6-series-datasheet?assetguid=9a087f24-4da2-4dc6-bd59-1178b7641895)
available as web text identifies BU as blue. Direct PDF download
returned HTTP 403; no bypass or exact old part/installed color
verification. The source symbol identifies SW2.5 anode and .6
cathode, with the button contacts parallel to the LED.

Keep schematic D1 and the BOM's explicit jumper alternative
separate. In a forced voltage-drop diagnostic only, select
0.6 V across D1 or zero across the optional jumper; use an
ideal pressed short or a declared 2/3.2 V LED boundary, with four
forced CTL5 voltages. These numbers are test stimuli, not actual
diode/LED I-V parameters. Eight of 24 cases refuse because the
forced drops would exceed the applied boundary; the other 16
agree with independent R4 1 kΩ KCL within 10⁻¹⁰
(maximum 4.45×10⁻¹⁶). Doubling R4 changes one current by 1.2 mA.
No actual CTL5 direction, mode/tap logic, LED brightness, resistor
or installed D1/jumper choice is inferred or altered.
