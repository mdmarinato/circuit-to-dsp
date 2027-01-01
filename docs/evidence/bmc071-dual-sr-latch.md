# BMC071 4HP Dual SR Latch — source boundary

The original BMC71 author page and four-page BMC071 PDF are pinned. The source describes two CD4001 NOR-based set/reset latches, each with two comparator-conditioned inputs and nominal +5 V output. The schematic and prose specify 0.01 µF ceramic input and bypass capacitors; the BOM lists seven 0.1 µF capacitors. The input RC time constants consequently differ by a factor ten (1 ms versus 10 ms), retained separately. Short pulses reduce but do not eliminate overlapping Set and Reset, and neither actual power-up state nor release ordering of the forbidden simultaneous-input condition is inferred.

Raster graph/convert requests return HTTP 422; page-2 visual review HTTP 200 needs review does not establish native topology. No actual capacitor population, physical NOR timing or complete DSP equivalence is claimed. See `database/source-revision-audits/bmc071-intake-1129.json`.

## Visible comparator/NOR routes

The original drawing reconciles 18 fixed resistors, nine drawn capacitors, six diode/LED directions, all 14 TL074 and 14 4001N visible pin roles, six functional jacks and ten numbered power-header roles. The four input comparators map separately to ON/Set and OFF/Reset; the two NOR pairs have cross-coupled Q and Q-bar roles, with the output and LED loaded from Q. Logic supply is the filtered positive rail and ground, not the negative rail. All seven drawn ceramic capacitors are preserved at 0.01 µF separately from the original BOM's 0.1 µF population. Native jack contacts, installed parts, board ground continuity and actual initial latch state are not established. See `database/source-revision-audits/bmc071-visible-roles-1130.json`.

## Four input RC paths and overlapping thresholds

Both source ceramic populations (0.01 and 0.1 µF) are evaluated on all four 100 kΩ input paths, four imposed input offsets and three source resistances. An independent PWL exponential recurrence and ngspice agree for all 24/24 cases (2048 frames at 48 kHz, worst 0.378 µV). Summing the conditional simultaneous Set/Reset threshold sample counts across both latch pairs and scenarios gives 1,924 samples with the drawn population and 6,912 with the BOM population. This demonstrates that the source discrepancy materially changes overlap exposure; it is not a fitted-capacitor or real comparator/NOR timing claim, and no forbidden-state release is guessed. See `database/source-revision-audits/bmc071-input-cap-variants-1131.json`.

## Settled Boolean state diagnostic

The two original cross-coupled NOR pairs are represented as possible settled state sets, not single invented initial states. Idle preserves a known state or the unknown stable possibilities; simultaneous active Set and Reset gives both outputs low (forbidden), and simultaneous release retains both complementary stable possibilities until an unambiguous Set/Reset arrives. The independently enumerated NOR fixed-point oracle matches 73,728 single-latch decisions across three initial masks and 524,288 dual-latch decisions across 65,536 four-step sequences. This is a settled Boolean diagnostic, not a model of finite gate delay, metastability, real power-up or simultaneous release ordering. See `database/source-revision-audits/bmc071-latch-states-1132.json`.

## Compiled settled-state diagnostic

A standalone C++ implementation independently enumerates the NOR fixed points and compares the full byte traces against the Python possible-state receipts. All four trace groups and 598,016 decisions are byte-identical, including known, unknown and forbidden masks. This is a compiled bounded-state diagnostic of the source Boolean feedback roles only; it does not simulate actual CD4001 propagation, initial state or release races and is not Vult, plugin or whole-circuit certification. See `database/source-revision-audits/bmc071-compiled-latch-1133.json`.

## Candidate CD4001B numbered roles and electrical table boundary

The pinned [TI CD4001B data sheet SCHS015C](https://www.ti.com/lit/ds/symlink/cd4001b.pdf), scanned functional diagram and electrical tables, reconciles all four candidate NOR pin groups and VSS/VDD pins with the source 4001N drawing. CD4001BE is a candidate 14-pin PDIP orderable, not installed-device identification. The recommended 3–18 V supply range includes the nominal source 12 V logic rail, but the candidate table gives low/high input and sourcing-current conditions at 5, 10 and 15 V only; no 12 V guaranteed threshold or drive row is interpolated. Propagation figures apply at 25 °C, 20 ns input edges, 50 pF and 200 kΩ loads; they are not the original loaded latch's delay or simultaneous-release timing. See `database/source-revision-audits/bmc071-cd4001-candidate-1134.json`.

## NOR output branch demand versus candidate table conditions

The source Q node drives the 2.7 kΩ/2.2 kΩ divider and a separate 1 kΩ LED branch directly. At the three candidate data-sheet output-high source-current test points (4.6 V at VDD 5 V, 9.5 V at 10 V, 13.5 V at 15 V), and a separate imposed 12 V Q level with no data-sheet guarantee row, fixed LED drops and three output loads produce 24/24 independent ngspice/closed-form matches. All 18 tabulated-condition load demands exceed the specified minimum 25 °C source-current capability at the corresponding test voltage. This does not prove a maximum available current or actual forced Q level. At imposed 12 V Q, unloaded external jack and 1.7 V LED drop, demand is approximately 12.75 mA even before CMOS feedback input current; the six 12 V cases have no direct table guarantee. Actual CD4001 output voltage, LED I-V and feedback load remain unqualified. See `database/source-revision-audits/bmc071-output-demand-1135.json`.

## Conditional comparator-to-logic levels

The pinned [TI TL074.301 candidate model](https://www.ti.com/lit/zip/SLOJ068), with existing linear POLY translation, is used in the original comparator role with forced source reference levels and a conditional diode drop driving the source 100 kΩ logic pulldown. Across 36 static cases, all raw signs agree. The 24 cases at tabulated CD4001 candidate 10/15 V supply points satisfy the corresponding candidate low/high criteria under these assumptions; all 12 nominal-source 12 V cases retain an untabulated logic classification rather than interpolating a guarantee. Non-15 V model use is diagnostic extrapolation. Actual diode I-V, input protection, comparator recovery and fitted NOR logic behavior remain unqualified. See `database/source-revision-audits/bmc071-comparator-logic-1136.json`.

## Translated four-comparator transient boundary

Both conflicting source RC populations drive four independent translated TL074 comparator sections, with the original 100 kΩ logic pulldowns and conditional fixed diode drop. Across 12 cases (2048 frames each), the raw candidate output signs differ from the instantaneous ideal input-reference signs at 96 sampled observations. At the tabulated CD4001 10/15 V candidate points, 32 conditional logic samples fall between the stated limits and 24 classified samples disagree with the instantaneous signs. All 32,768 nominal 12 V logic observations retain an untabulated classification, not a guessed logic level. No actual NOR state, metastability, real delay or fitted capacitor population is inferred. See `database/source-revision-audits/bmc071-comparator-transient-1137.json`.

## Author saw-input rising-segment holdout (CP1139)

The original manual explicitly allows saw-wave inputs. A rested synthetic 0–5 V linear rising segment was evaluated for both disputed capacitor values at 10 ms, 100 ms and 500 ms. Six independent ngspice and closed-form comparisons pass at the original threshold. At 100 ms, the drawn 0.01 µF population peaks at 0.0500 V and never crosses 12/101 V; the BOM 0.1 µF population peaks at approximately 0.49998 V and crosses at an ideal 2.713 ms (first observed sample 2.729 ms). Both cross at 10 ms and neither crosses at 500 ms. This is an isolated analog input holdout, not the actual fitted capacitor or comparator/NOR state. See `database/source-revision-audits/bmc071-saw-holdout-1139.json`.

## Artwork corroboration (CP1140)

The original page-4 board artwork, 84 × 36 mm with 14 mm jack spacing, visibly labels all four jack-adjacent capacitor sites and three IC-area ceramic sites .01. This independently corroborates the schematic/prose 0.01 µF labels rather than the 0.1 µF BOM. The photographed fitted components do not establish actual capacitance, and the source explicitly omits ground traces. TL074P, 4001N and all six W/T/S jack footprint labels are visible, but native numbered physical contacts and continuity remain unqualified. See `database/source-revision-audits/bmc071-board-population-1140.json`.
