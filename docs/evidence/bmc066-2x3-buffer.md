# BMC066 4HP 2×3 Buffer

- [Original author project](https://www.bartonmusicalcircuits.com/4hp/2x3buffer/index.html).
- [Original PDF](https://www.bartonmusicalcircuits.com/4hp/2x3buffer/documentation.pdf), page 2 drawing, page 3 BOM, page 4 board images.
- [Receipt](../../database/source-revision-audits/bmc066-intake-879.json) and [replay](../../scripts/check_bmc066_intake.py).

The original dual TL072 buffer has two independent inputs and three
series-resistor outputs per channel. The raw IN1 tip goes to the
IN2 switching contact; with IN2 unpatched both input 100 kΩ
shunt resistors load the same signal, not the first buffer's
output. Each output has its own 1 kΩ resistor. The schematic
and prose identify 0.01 µF supply bypass capacitors; the BOM
lists 0.1 µF. The BOM also lists one TL072 and two DIP
sockets; the actual population is unknown. The author warns
that the PCB trace image omits ground connections. Original
graph and conversion refuse the image PDF (HTTP 422), so
actual jack pins and native PCB continuity are unqualified.
No original schematic art is redistributed and no physical
or complete DSP equivalence is declared.

## Visible terminal roles and candidate jack drawing (CP880)

[Receipt](../../database/source-revision-audits/bmc066-visible-connectivity-880.json)
and [replay](../../scripts/check_bmc066_visible_connectivity.py) retain
70 logical visible incidences, including seven explicitly unwired
jack-normal contacts. IN2 uniquely has its normal wired to the
raw IN1 tip, not the buffered output. The author's PDF links
the PJ-323M orderable, and the previously pinned
[vendor drawing](https://www.taydaelectronics.com/datasheets/files/A-2557.pdf)
identifies candidate numbered contacts 3 sleeve, 4 tip and
5 normally closed. The original symbols do not expose their
physical contact numbers; the drawing cannot establish installed
PCB remap or omitted ground traces. The bypass and socket
population discrepancies remain unresolved.

## Six simultaneous loaded output DC cases (CP881)

[Receipt](../../database/source-revision-audits/bmc066-six-outputs-881.json)
and [replay](../../scripts/check_bmc066_six_outputs.py) use the original
raw IN1-to-IN2 switch contact and separate 100 kΩ input shunts
with all six 1 kΩ output series resistors. Four patched/unpatched
input masks, three drive pairs, three source impedance pairs and
three six-output load sets yield 108/108 conditional ngspice
comparisons at the 100 nV guard. With the normal closed, the
input shunts are 50 kΩ combined, not 100 kΩ. Incorrectly
normalizing from the buffered output changes a diagnostic
by 0.379 V. This is a finite ideal follower and imposed jack
condition, not actual TL072 drive or PCB/jack qualification.

## Compiled fixed six-output conditional route (CP882)

[Receipt](../../database/source-revision-audits/bmc066-six-vult-882.json)
and [replay](../../scripts/check_bmc066_six_vult.py) generate a
generic fixed ideal route preserving all six output values,
four jack states and three paired source/load profiles. Compiled
Vult JavaScript and native C++ both pass 12/12 profiles,
covering 294,912 scalar comparisons per host. JS partition and
reset replay and native repeated traces are exact; native float32
error is at most 82.4 nV. The amplitude guard rejects unsupported
host inputs. This is a six-output conditional ideal test, not
actual TL072 behavior, plugin ABI, jack continuity or physical
fidelity.

## Translated TL072 family candidate AC (CP883)

[Receipt](../../database/source-revision-audits/bmc066-candidate-ac-883.json)
and [replay](../../scripts/check_bmc066_candidate_ac.py) reuse the
previously pinned [TI TL072 model archive](https://www.ti.com/lit/zip/SLOJ067)
with the reviewed linear POLY translation, using two independent
candidate sections and forced 12 V/15 V rails. Four input masks,
three forced AC input vectors, two source/load sets and seven
frequencies yield 336/336 all-node responses and 3,360/3,360
individual checks against the separate finite ideal reference,
including 1,960/1,960 null observations. Original model's native
POLY support remains unqualified and 12 V is an extrapolation
diagnostic. Actual fitted opamp, supply network, jack mapping
and physical circuit remain unqualified.

## Conditional translated TL072 DC and rail refusals (CP884)

[Receipt](../../database/source-revision-audits/bmc066-candidate-dc-884.json)
and [replay](../../scripts/check_bmc066_candidate_dc.py) use the
same translated family model at forced 12 V/15 V rails and
holdout DC input levels, four input masks and two six-output
load sets. Six cases are refused by the necessary ideal rail
bound; 48 of the 58 remaining cases pass 10 mV against the
finite ideal reference. Ten numeric refusals remain (maximum
1.032 V), rather than widening the limit or equating the
small-signal AC result with large-signal performance. Native
POLY, actual fitted common-mode headroom and PCB continuity
are not qualified.

## Conditional output compression isolation (CP885)

[Receipt](../../database/source-revision-audits/bmc066-candidate-headroom-885.json)
and [replay](../../scripts/check_bmc066_candidate_headroom.py) retain all
ten numeric and six necessary rail refusals from CP884. The ten failing
rows have at most 27.76 µV input-node error but at least 0.7497 V buffer
error. Independently imposing both previously measured input nodes,
with the same forced rails and output loads, reproduces all ten
translated-model output results within 12.1 pV (1 µV replay limit).
This localizes the large error to the candidate follower/output model,
rather than the original source-resistance or jack-normal routing.
It does not establish an actual fitted TL072's output swing,
common-mode behavior, or physical circuit fidelity.

## Conditional original rail RC alternatives (CP886)

[Receipt](../../database/source-revision-audits/bmc066-power-alternatives-886.json)
and [replay](../../scripts/check_bmc066_power_alternatives.py) compare the
visible 10 Ω series resistor and 10 µF bulk capacitor per rail with
both documented bypass values (0.01 µF schematic/prose, 0.1 µF BOM).
Two imposed supply levels, each driven rail and nine frequencies
yield 72/72 unloaded ideal RC responses, including the other rail's
null, within 1e-10 V/V of the analytic transfer. No bypass value is
selected as actually fitted. ESR, source impedance, shared package
load, ground continuity and signal-rail coupling are outside this
boundary.

## Independent fixed finite ideal holdouts (CP887)

[Receipt](../../database/source-revision-audits/bmc066-vult-holdouts-887.json)
and [replay](../../scripts/check_bmc066_vult_holdouts.py) compare both
actual compiled Vult hosts against independent ngspice DC basis solves
of the six-output linear topology. Four masks and two new impedance
and six-load profiles yield 8/8 profiles per host, 196,608 scalar
comparisons per host with bounded synthetic input frames. Native
maximum difference is 68.3 nV; the prior JS and native limits are
unchanged. The SPICE reference is a linear basis replay, not measured
time-domain TL072 response, supply or hardware qualification.
