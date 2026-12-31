# Len Popp voltage-controlled digital LFO source

## Exact original legacy inventory and firmware (checkpoint 563)

The [original DigiLFO project](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/LFO-DigiVC)
is registered at the existing pinned catalog revision. The
module design's README declares CC BY 4.0. The original sketch,
TimedTask header and numerical-table generator implementation
have separate MIT-style permission notices; the provided table
and generator header are exact source artifacts, not authored
replacements. Seventeen original assets (schematics, PCB guide,
libraries, project/BOM, PDFs and five firmware/generator files)
have both SHA-256 and exact Git blob SHA-1. No original source
or firmware is redistributed by this receipt.

The author identifies KiCad 5.1.10-1, Arduino IDE 1.8.18,
optional Visual Studio 2019 table generation, and an ATmega328P
controller with three waveform outputs. The author PCB is a
placement guide on external Delptronics MCS boards, not a
complete fabricated PCB. Author rate, waveform and CV tracking
statements are source descriptions only.

[Diagnostic](../../scripts/check_len_digilfo_intake.py) and
[receipt](../../database/source-revision-audits/len-digilfo-intake-563.json)
recover two literal reachable legacy sheets and 110 component
unit blocks: 47 power symbols and 63 non-power unit blocks,
58 distinct non-power literal reference strings. Two separate
100 nF capacitor blocks both bear **C?**, with original stamps
610DAFA9 and 610DB012. They remain unannotated, not assigned
new reference numbers. The local library has 31 definitions;
the two external DAC symbol instances MCP4821/MCP4822 are not
bound to the actual author's installed library.

Both original KiCad 10.0.8 export and byte-identical local
cache-alias diagnostic return exit 0 and two sheets, but zero
components, nets or contacts. Both are refused. Original
firmware is identified, not compiled or executed yet. No
source connectivity, arbitrary substitution, complete DSP
or physical equivalence is certified.

## Exact historical DAC aliases and literal pin geometry (checkpoint 564)

[Diagnostic](../../scripts/check_len_digilfo_literal_pins.py) and
[receipt](../../database/source-revision-audits/len-digilfo-literal-pins-564.json)
read the source local library and the official [KiCad 5.1.10
Analog_DAC library](https://gitlab.com/kicad/libraries/kicad-symbols/-/raw/5.1.10/Analog_DAC.lib),
tag commit 6dec5004b6a2679c19d4857bda2f90c5ab3a5726, SHA-256
7538546b88d14b678068219cb67b792acd1df04197273b2fa3efa978836c0cbb.
The names MCP4821 and MCP4822 are actual aliases of MCP4801 and
MCP4802 in that version, not missing or guessed definitions.
Sixteen external literal DAC pin declarations and all local
orientation/unit transforms yield 279 pin declarations (232
non-power and 47 power), five coincident coordinate groups,
and one pinless H1 construction-set declaration. The two C?
symbols retain their original stamp identities, with no numbering
change; no repeated electrical identity pin is inferred.
This is an exact version-matched symbol reconstruction, not
the author's actual installed library, net graph, board continuity,
firmware execution or physical certification.

## Literal legacy graph with original stamp identities (checkpoint 565)

[Diagnostic](../../scripts/check_len_digilfo_wire_graph.py) and
[receipt](../../database/source-revision-audits/len-digilfo-wire-graph-565.json)
apply the already tested explicit wire-endpoint, junction and label
rules to the root and child sheets. The only hierarchical child
has no declared sheet pins. There are 287 segments, 49 explicit
junctions, 21 global labels, eight local labels, 20 explicit
no-connects and 75 unsplit crossings kept disconnected. All 279
pin declarations are represented in 85 partitions: 65 connected or
named and 20 explicit no-connect; no unmarked single-pin or
wire-only partitions. The original named CV-IN-1 and POT-IN-1
share one partition by the literal anchors; no alias is invented.
Five unannotated original symbol stamps are explicitly retained:
two C?, one FTDI J?, and two #PWR? instances. They are not
renumbered and non-power electrical identities use their stamps.
The actual original CAD export remains unqualified; no board
assembly, firmware execution or physical fidelity is asserted.

## Original guide partitions and documentary annotation candidates (checkpoint 566)

[Diagnostic](../../scripts/check_len_digilfo_board_partition.py) and
[receipt](../../database/source-revision-audits/len-digilfo-board-partition-566.json).
The original placement guide has 86 net codes (including zero),
58 footprints, four anonymous plated pads and 232 numbered contacts.
With source stamp identities retained, all 222 common contacts
match bijectively across 84 groups; ten source pins belong to the
two unannotated C? and the J? connector, while ten board-only pin
numbers belong to C7, C8 and J1. No source reference is invented.

Exhaustive value-compatible candidate assignments between just those
three original unannotated stamp declarations and board references
yield two possible permutations. Only one preserves the entire
232-contact/85-group partition: C?@610DAFA9→C7, C?@610DB012→C8,
J?@610DB006→J1. Swapping the capacitor assignment splits four
source groups and merges four board codes. This is independent
documentary evidence of the compatible annotation, not a source
edit or proof of physical installed parts. The exact original
unannotated references and external MCS placement-guide limitation
remain visible; no source or hardware claim promoted.

## Reconstructed original lookup-table generator (checkpoint 567)

[Diagnostic](../../scripts/check_len_digilfo_table_generator.py)
and [receipt](../../database/source-revision-audits/len-digilfo-table-generator-567.json)
compile the original generator and header unchanged on the
available G++ 14.2.0 host. A plain compile fails because the
historic Visual Studio-oriented source relies on transitive math/
integer includes and the Microsoft integer spelling. Explicit host
compatibility flags supply cmath/cstdint and alias __int64 to
long long, without altering any source bytes or constants.
Two separate builds reproduce the author's entire provided
numtables.h exactly after only CRLF/LF normalization: 1384/1384
integers (513 sine, 615 frequency-map and 256 LED-map entries,
including interpolation endpoints). Both frequency and LED maps
are nondecreasing; the sine first/last entry is 32768 with range
0–65535. This is actual regenerated published data, not a new
oscillator design, author Windows binary identity, AVR execution
or physical equivalence.

## Historical official AVR recipe compile (checkpoint 568)

[Diagnostic](../../scripts/check_len_digilfo_avr_build.py) and
[receipt](../../database/source-revision-audits/len-digilfo-avr-build-568.json)
reuse the independently pinned official toolchain artifacts from
the Envelope2 study, with the same author's Arduino IDE 1.8.18
declaration. This is a documented reconstruction, not proof
of the actual user's or author's historical build installation.
Official AVR core 1.8.3 and GCC 7.3.0 build the unchanged original
DigiLFO sketch, TimedTask and exact numtables.h for ATmega328P,
16 MHz, using the historical Uno recipe and Arduino.h injection.
Two fresh builds generate identical loadable Intel HEX SHA-256
97c7a71e7fc98af520a1cef8303698843dc2d55398f30b657b1d4f5be9ff9a09,
with debug-path-dependent ELF hashes kept separate. Sections:
6818 B text, 152 B data, 285 B BSS (6970 B flash, 437 B static
SRAM). The exact first ELF is preserved locally for emulation;
no binary is redistributed. This confirms compilation, not actual
AVR execution, timing, SPI electrical behavior, or physical fidelity.

## Actual AVR three-word SPI and timing capture (checkpoint 569)

[Harness](../../scripts/len_digilfo_avr_probe.c),
[diagnostic](../../scripts/check_len_digilfo_avr_frames.py) and
[receipt](../../database/source-revision-audits/len-digilfo-avr-frames-569.json)
execute the exact CP568 ELF in the previously verified simavr
revision/library, not a reconstructed oscillator. Three 16 MHz,
5 V emulator scenarios independently drive ADC and waveform/range
pins: low-range zero CV sine; maximum CV with alternate waveform
switch; maximum CV sine. Two repetitions per test reproduce the
raw traces exactly. All 7473 completed ISR frames contain the
original **DAC1 A → DAC1 B → DAC2 A**, six bytes rising within
the correct inhibited LDAC/CS port selection and one output
latch per frame. Both observed modes run (1464 alternate frames,
6009 sine frames). Timer1 compare cadence is independently
measured at nominal 800 cycles; pending-to-ISR latency spans
0–113 cycles. ISR durations are 635 cycles for sine, 459 for
alternate, all less than the nominal 800-cycle period in these
observations. Latch intervals vary (629–911 cycles overall),
not falsely treated as uniform physical DAC updates. Wrong
chip select and wrong CTC compare mutations are refused.
The actual independent numerical waveform/word oracle remains a
separate next gate, as do electrical SPI edges, analog DAC,
source board and physical fidelity.

## Independent integer oracle against actual AVR words (checkpoint 570)

[Diagnostic](../../scripts/check_len_digilfo_avr_words.py) and
[receipt](../../database/source-revision-audits/len-digilfo-avr-words-570.json).
The three actual emulator captures repeat CP569's exact raw hashes,
and compare each frame independently against the original published
tables and integer arithmetic. Phase increments before rendering;
sine interpolation uses integer bins 0/170/341 and three-bit
integer weights, not ideal 0/120/240-degree phase. Alternate
saw/triangle/square uses exactly the source word/bit interpretation.
All 22,419 DAC SPI words and 7473 LED values match exactly; all
frame-to-frame phase transitions and timer counter increments match.
The two maximum-CV scenarios observe 52 lower-24-bit wraps and six
actual sine bin-511 interpolation frames. CV 0 and CV 1227 yield
increments 49 and 183969; the latter accesses both entries 613/614.
Replacing the final frequency-table lookahead with its first
entry changes the increment by 92576. Phase-before-render and
swapped-channel counterexamples produce substantial word mismatches.
The 92 foreground/startup transition frames are retained, rather
than assuming the saved CV and phase increment update atomically.
No actual full 32-bit phase rollover was observed yet. Physical
DAC, analog chain, installed timer clock and whole source remain
unqualified.

## Extended native phase rollover in both modes (checkpoint 571)

[Diagnostic](../../scripts/check_len_digilfo_avr_rollover.py) and
[receipt](../../database/source-revision-audits/len-digilfo-avr-rollover-571.json)
extend only the emulator harness's bounded runtime. The three
original CP569 default capture hashes are replayed bit-identically,
and each maximum-CV long scenario is repeated for 21,000,000
emulator cycles (1.3125 s nominal at 16 MHz). Both repeats are
identical. A full 32-bit original phase rollover is directly
observed in each mode: before 4,294,940,584, increment 183,969,
after 157,257. The alternate-mode latch follows at cycle
18,709,307; sine at 18,709,484. Across 52,482 complete ISR frames,
157,446 actual DAC words and 52,482 LED values agree exactly
with the independent source-table integer oracle. The two runs
preserve nominal 800-cycle compare cadence, ISR duration 459/635
cycles and observed pending latency and latch jitter. All statements
remain emulator-only; no physical ADC/DAC, electrical SPI edges,
installed board or real-time hardware qualification.

## Actual dynamic ADC, range and waveform-task transitions (checkpoint 572)

[Harness](../../scripts/len_digilfo_avr_dynamic_probe.c),
[diagnostic](../../scripts/check_len_digilfo_avr_dynamic.py)
and [receipt](../../database/source-revision-audits/len-digilfo-avr-dynamic-572.json)
execute the same exact ELF with eight explicit control windows
(ADC mV and original range/wave input pin states). Two repeats
match the raw traces exactly. The observed ADC conversion codes
in each stable window agree with the imposed 5 V emulator
reference. Independent integer knob ×8/10, range offset 0/205/410,
and CV clamp 1227 produce eight exact CV codes
265, 675, 675, 1227, 592, 459, 410, 0. All 5996 settled
frames match the independently derived phase increment.
All 19,473 actual SPI words and 6491 LED values across both modes
and transitions match the independent word oracle, with 54
foreground transition frames separately retained.
Waveform task changes are observed after 647,314 and 483,316
cycles (~40.46 ms and 30.21 ms), not asserted instantaneous,
and remain within the declared 51 ms periodic task plus one
millisecond tolerance. The wrong unscaled knob oracle differs.
This is actual original firmware behavior under synthetic
emulator pin drives, not physical CV scaling or analog DAC
qualification.

## Original firmware pins, DAC outputs and analog lane topology (checkpoint 573)

[Diagnostic](../../scripts/check_len_digilfo_analog_topology.py)
and [receipt](../../database/source-revision-audits/len-digilfo-analog-topology-573.json)
bind 35 exact source partition witnesses. The original compiled
firmware's pin CS1, CS2, LDAC map to source U2.15, U2.16 and
U2.14 respectively; MOSI/SCLK and the actual source MCP4822
dual/MCP4821 single pins are wired explicitly. The source BOM's
actual MCP4822-E/P, MCP4821-E/P, TL074BCN and ST regulator
identities are retained. The DAC lanes are U3.8 (VA)→U5.14,
U3.6 (VB)→U5.7, U4.8 (Vout)→U5.8. Each original lane has
47 kΩ/3.3 nF input filter, non-inverting 30 kΩ feedback and
20 kΩ reference resistor, and 1 kΩ series output. U5A's
reference divider is literal 10 kΩ and 20 kΩ from +5V/GND.
The same-number, same-name J10/J11 header mapping conditionally
takes these lanes to panel J6/J7/J8, not an independently
proven physical mating/assembly. ADC0/ADC1 and range/wave
source partition identities are also exact. No DAC voltage,
actual 5 V rail, output transfer or physical claim yet.

## Documented nominal DAC voltage mapping (checkpoint 574)

[Diagnostic](../../scripts/check_len_digilfo_dac_codes.py) and
[receipt](../../database/source-revision-audits/len-digilfo-dac-codes-574.json)
pin the official Microchip [MCP4821 data sheet](https://ww1.microchip.com/downloads/en/devicedoc/22244b.pdf)
(SHA-256 e4bf1d222bf746efca9cbc5e7f10518b19bb1cefebcadf35a337d5e3460df9da)
and [MCP4822 data sheet](https://ww1.microchip.com/downloads/en/devicedoc/20002249b.pdf)
(SHA-256 1f0b231636222ea5bf4147dde3e54a7c1a2f39b0eac14e2e4320ff8d2a4dc765).
Their 12-bit nominal transfer equation uses 2.048 V internal
reference and the original firmware's active gain-2 bit state:
1 mV per code, code 4095 nominal 4.095 V (not 4.096 V).
Exact raw emulator replay of CP569 decodes all 22,419 actual
SPI words across the three source lane identities U3.8/U3.6/U4.8,
with independent rational evaluation of the documented equation.
Both maximum-CV captures span codes 0–4095 on all three lanes.
Wrong gain, shutdown and wrong channel-bit controls refuse.
This establishes the nominal mathematical conversion, not
the actual DAC's code-dependent INL, offset, settling, reference
tolerance, actual supply or physical voltage.

## Exact three analog output DC paths with nominal DAC forcing (checkpoint 575)

[Diagnostic](../../scripts/check_len_digilfo_output_dc.py) and
[receipt](../../database/source-revision-audits/len-digilfo-output-dc-575.json)
bind the source's three 47 kΩ/3.3 nF input paths, TL074 reference
buffer (10 kΩ and 20 kΩ divider), non-inverting 30 kΩ/20 kΩ
gain/offset and 1 kΩ series outputs. The established translated TI
TL074.301 macro runs with forced ±12 V supplies, explicitly
forced 4.9/5/5.1 V regulator boundary, 10 kΩ/100 kΩ/1 MΩ loads
and five simultaneous nominal DAC-code triplets. All 180 actual
DC observations across 45 cases agree with independent affine
equations within 20 mV, maximum 0.22832 mV. Doubling the first
feedback resistor changes one reading by 4.95 V.
At nominal 5 V regulator, the ideal **unloaded** output endpoints
are −5.000 and +5.2375 V, not symmetric ±5 V by assumption.
No actual DAC reference/INL, regulator tolerance/loading, TL074BCN
package, physical jack mating or final hardware output is verified.

## Actual conditional output transfer across LFO and wideband probes (checkpoint 576)

[Diagnostic](../../scripts/check_len_digilfo_output_ac.py) and
[receipt](../../database/source-revision-audits/len-digilfo-output-ac-576.json)
execute the same original three output stage and shared reference
topology, translated TL074 single-channel instances, forced
nominal DAC DC bias 2.048 V, nominal +5 V regulator boundary
and independent one-hot AC port drives. Three declared loads and
nine frequencies span 0.06 Hz to 60 kHz. All 180 observations
through 220 Hz (the author's stated LFO rate range endpoints)
pass 0.1 dB/2° or the separate 1 µV zero-target absolute limit.
Across the entire wider 324-point diagnostic, 207 pass:
72/81 nonzero targets and 135/243 zero targets.
The 117 wideband refusals remain (108 shared-reference/other-lane
zero-target residuals, nine driven 60 kHz phase cases), maximum
3.343 µV zero-target residual and 2.552° driven phase deviation.
The original source remains unchanged. No physical DAC impedance,
real package coupling, operating-rate measurement, full waveform
output or whole-circuit hardware claim follows.

## Actual emulator DAC stream to conditional native analog output (checkpoint 577)

[Diagnostic](../../scripts/check_len_digilfo_dac_to_output.py)
and [receipt](../../database/source-revision-audits/len-digilfo-dac-to-output-577.json)
use exact replayed CP569 latch cycles and nominal DAC code voltages
for two settled maximum-CV windows (240 frames in each of the
alternate and sine modes). The observed *emulator* latch timeline
is nonuniform; the selected windows span 790–810 cycle/791–810
cycle intervals. Code voltages force the original three output
paths and shared reference in the translated TI TL074 macro with
100 kΩ loads. The force is an idealized 1 ns transition, not
the actual DAC transient or electrical SPI. At a fixed 10 µs after
each latch, 1440 native analog observations agree within 30 mV
with independent causal ZOH RC integration, initial state
explicitly steady at the first nominal code. Largest output error
is 7.10 mV alternate and 0.922 mV sine. Swapped lanes differ by
4.656 V/8.643 V; replacing actual observed intervals with a
uniform 800-cycle schedule changes the ideal reference by up to
8.318 mV/3.170 mV. This verifies the conditional original
firmware-to-output path, not actual DAC settling or physical
latch timing, output hardware or 1:1 physical qualification.
