# BMC062 Simple Blend: original source intake

[Author module page](https://www.bartonmusicalcircuits.com/blend/index.html)
and [original documentation](https://www.bartonmusicalcircuits.com/blend/documentation.pdf)
are referenced by exact metadata. Redistribution rights are not
established; no author PDF or PCB image is redistributed.

## Checkpoint 655

[Diagnostic](../../scripts/check_bmc062_intake.py) and
[receipt](../../database/source-revision-audits/bmc062-intake-655.json)
confirm the current author page/PDF match both archived SHA-256s.
The five-page PDF graph/convert refuse 422, and the raster
schematic page 2 needs review. Both visible channels use
grounded-wiper blend loading and two inverting amplifier
stages. The author documents 220 kΩ second-stage feedback
and a first-run 100 kΩ PCB silkscreen error; the fitted
part in any actual board is unknown. Supply bypass data
differ: schematic/text 0.01 µF vs parts list 0.1 µF.
The original prose divider estimates need to be checked with
the visible summing resistors as loads, not accepted as
physical transfer evidence. No native pin/net or complete
DSP is certified.

## Checkpoint 656: loaded blend rather than unloaded divider

[Diagnostic](../../scripts/check_bmc062_loaded_blend.py)
and [receipt](../../database/source-revision-audits/bmc062-loaded-blend-656.json)
exercise the standard visible blend-channel boundary with
hypothetical linear amplifiers, both input paths and explicit
source/output load alternatives. All 120 actual ngspice DC
cases agree with independent ideal KCL (worst 31.35 µV,
100 µV limit). The summing resistors load the grounded-wiper
dividers: for an ideal source and virtual summing ground,
the active endpoint divider is 1/3, the midpoint divider
is 1/4, not the simplified unloaded 1/2 and 1/3 estimates.
Equal same-polarity midpoint input produces nominal 1.1 V/V
before the output series resistor; opposite-polarity inputs
cancel. Substitution of the documented erroneous 100 kΩ
silkscreen value for 220 kΩ feedback is detected by 0.300 V.
Actual fitted resistor, rotary behavior, real op-amp and
complete physical fidelity remain unknown.

## Checkpoint 657: conditional translated TL074 blend

[Diagnostic](../../scripts/check_bmc062_loaded_tl074.py)
and [receipt](../../database/source-revision-audits/bmc062-loaded-tl074-657.json)
apply the pinned translated TI TL074 family model to the
same visible loaded blend boundary with ±12/±15 V rails,
two hypothetical output loads, electrical endpoints/center
and four independent/signed input vectors. 360/432 cases
(1972/2160 individual observations) meet 0.1 dB/2° or
1 mV/V absolute null limits. 748/756 null observations pass,
and the 72 case refusals occur at 40 and 60 kHz.
The actual fitted feedback resistance, rotary travel,
installed op-amp and complete physical response remain
unqualified.
