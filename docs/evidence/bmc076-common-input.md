# BMC076 Common Input Logic Gates

Michael Barton's [project](https://www.bartonmusicalcircuits.com/4hp/cand/index.html)
and [build document](https://www.bartonmusicalcircuits.com/4hp/cand/Documentation.pdf)
are external. Save both under their original filenames for
`python -m scripts.check_bmc076_intake DIRECTORY`. Page 2 requires review.
The [intake](../../database/source-revision-audits/bmc076-intake-1178.json)
records HTTP 422 for conversion and graph extraction.

## Connections and population

[Page 2 review](../../database/source-revision-audits/bmc076-roles-1180.json)
accounts for both 14-pin devices, seven jack functions, four switching
diodes, three LEDs, five capacitors and ten header positions. Four 1 kΩ
resistors are visible, including the divider bottom. The parts list
calls for five. The OU switch stubs overlap the shunt symbols without
a confirmed junction. Board ground fill is absent from the artwork.
The [six alternative pinouts](bmc072-four-input-logic.md) and
[TL074 candidate](bmc069-gate-to-trigger.md) are reused only as pin
references. The shared CIN receiver feeds pins 1, 8 and 5. Output
pins 3, 10 and 4 feed OU1, OU2 and OU3 respectively.

## Evidence and limits

Run `python -m scripts.check_bmc076_compiled` to replay the
[settled host comparison](../../database/source-revision-audits/bmc076-compiled-1183.json).
All 96 binary words agree across Vult JavaScript and generated C++.
Enumerating compatible words gives 486 joint masks per host with 310
ambiguous results. Each word uses one CIN. The bench selector chooses
one of six chip populations. It represents no physical switch.

Run `python -m scripts.check_bmc076_dc` for the
[DC comparisons](../../database/source-revision-audits/bmc076-dc-1190.json).
The text says 12 mV. The unloaded 100 kΩ/1 kΩ reference gives 118.81 mV
at 12 V. Imposed input loads and bias yield 19 opposite decisions and
four ties over 72 cases. Choosing the interpretation independently per
channel admits extra output tuples in 2,134 of 3,750 cases.
The candidate CD4001B has no 12 V threshold row. All 24 LED and
divider demands at its tabulated test points exceed minimum guaranteed
drive. This cannot determine maximum current. A forced 12 V high gives
5.388 V at the unloaded divider. Coupling the three branches to the
filtered positive rail with 1/10/100 kΩ loads and imposed 2.2 V LED
drops gives up to 368.24 mV rail drop, excluding chip currents.
All 789 conditional probe comparisons pass at 10 nV, with current
probes scaled to 1 V/mA. No propagation, recovery, dynamic rail behavior,
installed chip, native continuity, ABI or physical capture is verified.
