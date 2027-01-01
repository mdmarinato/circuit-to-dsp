# BMC071 4HP Dual SR Latch — source boundary

The original BMC71 author page and four-page BMC071 PDF are pinned. The source describes two CD4001 NOR-based set/reset latches, each with two comparator-conditioned inputs and nominal +5 V output. The schematic and prose specify 0.01 µF ceramic input and bypass capacitors; the BOM lists seven 0.1 µF capacitors. The input RC time constants consequently differ by a factor ten (1 ms versus 10 ms), retained separately. Short pulses reduce but do not eliminate overlapping Set and Reset, and neither actual power-up state nor release ordering of the forbidden simultaneous-input condition is inferred.

Raster graph/convert requests return HTTP 422; page-2 visual review HTTP 200 needs review does not establish native topology. No actual capacitor population, physical NOR timing or complete DSP equivalence is claimed. See `database/source-revision-audits/bmc071-intake-1129.json`.

## Visible comparator/NOR routes

The original drawing reconciles 18 fixed resistors, nine drawn capacitors, six diode/LED directions, all 14 TL074 and 14 4001N visible pin roles, six functional jacks and ten numbered power-header roles. The four input comparators map separately to ON/Set and OFF/Reset; the two NOR pairs have cross-coupled Q and Q-bar roles, with the output and LED loaded from Q. Logic supply is the filtered positive rail and ground, not the negative rail. All seven drawn ceramic capacitors are preserved at 0.01 µF separately from the original BOM's 0.1 µF population. Native jack contacts, installed parts, board ground continuity and actual initial latch state are not established. See `database/source-revision-audits/bmc071-visible-roles-1130.json`.

## Four input RC paths and overlapping thresholds

Both source ceramic populations (0.01 and 0.1 µF) are evaluated on all four 100 kΩ input paths, four imposed input offsets and three source resistances. An independent PWL exponential recurrence and ngspice agree for all 24/24 cases (2048 frames at 48 kHz, worst 0.378 µV). Summing the conditional simultaneous Set/Reset threshold sample counts across both latch pairs and scenarios gives 1,924 samples with the drawn population and 6,912 with the BOM population. This demonstrates that the source discrepancy materially changes overlap exposure; it is not a fitted-capacitor or real comparator/NOR timing claim, and no forbidden-state release is guessed. See `database/source-revision-audits/bmc071-input-cap-variants-1131.json`.
