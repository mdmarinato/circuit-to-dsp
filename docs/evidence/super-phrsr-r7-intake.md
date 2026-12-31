# Super Synthesis PHRSR revision 7: hardware and firmware intake

[Original author folder](https://github.com/supersynthesis/eurorack/tree/95bfdeef4712208439dd99124231f5c0bdf0751f/Production%20Modules/PHRSR),
by Chris McDowell. The author's two README files specify CC0. The
module is a hybrid sequencer rather than an audio effect; circuit
conversion does not establish its firmware-dependent behavior.

## Checkpoint 638

[Diagnostic](../../scripts/check_super_phrsr_intake.py) and
[receipt](../../database/source-revision-audits/super-phrsr-intake-638.json)
bind 17 original assets by SHA-256 and Git blob identity:
two READMEs, original schematic PDF and panel, native schematic
and both PCB files, BOM/placement and three manufacturing archives,
firmware README, selected application/pin/config sources and the
provided 2024 ELF. The selected firmware sources do not constitute
a complete build archive. The firmware binary was read as bytes
and its little-endian ARM ELF32 executable header checked, with
a malformed magic negative control. It was not executed or flashed.

Actual HTTP native DCH graph/convert refuse 415. The PDF's two
vector pages (2008/1332 vector objects) return needs_review,
with graph/convert 422. Source BOM lists STM32F334K8, but the
selected V4 project .ioc specifies STM32F334K4Tx. The provided
binary's filename has a 2024 label. These identifiers are preserved;
none proves installed part, memory target or source-to-binary equivalence.
The catalog distinguishes firmware source and binary identity.
No native netlist or complete/playable DSP is qualified.

## Checkpoint 639: main and panel manufacturing identities

[Diagnostic](../../scripts/check_super_phrsr_manufacturing.py)
and [receipt](../../database/source-revision-audits/super-phrsr-manufacturing-639.json)
confirm 58/58 exact BOM/placement designators, 46 bottom and
12 top, all inside the main board's original outline
(x=0.635–29.845 mm, y=0–104.14 mm). Main archive CRC
checks pass for twelve entries, with eight drill-tool diameters.
The original BOM marks C8 DNP even though the placement CSV
contains a C8 centroid. Do not infer population from that centroid.

The independent 2022 panel and 2023 no-border panel archives
pass CRC for 11 and 9 entries respectively. Their first
closed outer rectangles match (approximately 30 mm × 128.5 mm),
but their archive files are distinct; cutouts, panel differences,
native copper connectivity or manufacturing equivalence are not
qualified. Renamed and duplicated placement designators are refused.

## Checkpoint 640: numbered source roles and firmware boundaries

[Diagnostic](../../scripts/check_super_phrsr_visual_firmware.py)
and [receipt](../../database/source-revision-audits/super-phrsr-visual-firmware-640.json)
bind the manually inspected original PDF and pinned firmware
source. Ten printed MCU signal pins are recorded. Static GPIO
reads map the firmware left, right and steps buttons to PB4,
PA1 and PA2, corresponding to schematic S3, S1 and S2.
The physical panel orientation is not inferred. CLK_IN is PB7,
and the source explicitly reacts to the GPIO falling edge,
not an ambiguous textual edge comment. The visible transistor
front end and PB6 normalled-jack path remain distinct from
actual switch and logic-level behavior.

The source writes sequence B to DAC1 channel 1 (visible AOUT)
and sequence A to DAC1 channel 2 (visible BOUT); do not rename
these into an assumed correspondence. Buffer indices DC=0 and
RATE=1 are static source observations; the actual ADC scan and
firmware/binary mapping are not yet qualified. AOUT/BOUT show
100 kΩ/100 kΩ noninverting stages with 1 nF feedback capacitors;
CLK shows no feedback capacitor. The original PDF LEDs D4–D6
are marked VAOL-3MAE2, whereas the BOM specifies VAOL-3LAE2.
Actual fitted LED orderable remains unknown. The reset capacitor
C8 remains DNP. Three deliberate edits (button, DAC sequence,
LED orderable) are detected; no firmware execution or native
pin/net qualification occurred.

## Checkpoint 641: original archived ELF payload identity

[Diagnostic](../../scripts/check_super_phrsr_firmware_identity.py)
and [receipt](../../database/source-revision-audits/super-phrsr-firmware-identity-641.json)
pin nine additional author firmware/configuration assets,
including the archived Debug ELF/BIN and linker source.
The standalone 2024 ELF and Debug ELF differ at 492,260
whole-file byte positions but share the three program headers
and exactly the same 10,856 flash payload bytes. The payload
matches the original Debug BIN byte-for-byte. Changed payload
and truncated header controls are rejected. This proves
archived load-image identity, not a rebuild of the source or
actual installation. No ELF has been executed or flashed.

The static source confirms ADC regular ranks 1=channel11/PB0/DC,
2=channel12/PB1/RATE, two-element circular DMA, 12-bit resolution
and 601.5-cycle acquisition setting. TIM3 source sets ARR 45000,
prescaler 0 and CKD DIV4. The IOC declares 8 MHz SYSCLK,
the startup source initializes a 72 MHz SystemCoreClock variable
and selects the HSI/2 ×16 PLL branch. These are not interchangeable
clock frequencies; actual timer period and hardware clock
remain unqualified. The linker file declares 16 KiB flash,
whereas the board BOM's K8 part remains distinct from the
K4 project target. Source-to-binary reproducibility remains
unqualified.

## Checkpoint 642: separate DAC output feedback response

[Diagnostic](../../scripts/check_super_phrsr_dac_output.py)
and [receipt](../../database/source-revision-audits/super-phrsr-dac-output-642.json)
compare the original AOUT/BOUT 100 kΩ feedback with 1 nF
and the capacitor-free CLK feedback. All three retain 100 kΩ
to ground and 1 kΩ output series resistance. Independent
ideal KCL predicts a 1591.55 Hz feedback RC pole and a
noninverting shelf from gain 2 towards gain 1 for A/B,
not for CLK. Actual ngspice with hypothetical finite-gain
amplifier and three forced load hypotheses meets the
strict 1e-7 V/V numerical bound in 57/81 cases. The 24
A/B numerical refusals are retained; worst residual is
1.864e-7 V/V. Removing the original capacitor causes an
approximately 0.988 V/V error at 10 kHz. No actual TL072,
DAC impedance, LED branch or whole-circuit behavior is qualified.

## Checkpoint 643: translated TL072 family output boundary

[Diagnostic](../../scripts/check_super_phrsr_dac_output_tl072.py)
and [receipt](../../database/source-revision-audits/super-phrsr-dac-output-tl072-643.json)
use a previously pinned translated TI TL072 family model
with explicit ±12 V rails, forced DAC voltage and the same
three hypothetical output loads. DC 27/27 meet 10 mV
(worst 0.216 mV); AC 80/81 meet 0.1 dB and 2°. CLK
with 10 kΩ load at 60 kHz refuses at 2.0234°.
Removal of the original A/B feedback capacitor is still
distinguishable (0.987 V/V at 10 kHz). The earlier CP642
24 strict ideal numerical refusals remain unchanged.
These conditional tests are separate criteria and do not
certify actual TL072D grade, DAC or LED loading, the
firmware-dependent output, or physical fidelity.

## Checkpoint 644: original panel ADC passive filter

[Diagnostic](../../scripts/check_super_phrsr_adc_panel.py)
and [receipt](../../database/source-revision-audits/super-phrsr-adc-panel-644.json)
bind the exact author-archived P0915N-EC15BR10K datasheet
orderable and the visible 10 kΩ/100 nF RATE/DC networks.
360/360 actual ngspice AC cases meet the 1e-8 V/V bound
(worst 2.46e-13), over three total-resistance alternatives,
five electrical fractions, eight frequencies and open/
100 kΩ/1 MΩ hypothetical static ADC loads. The nominal
unloaded midpoint has 2.5 kΩ Thevenin resistance and a
636.62 Hz pole. Wrong 10 nF is detected.

An initial invalid bench stimulus was traced to the existing
reference-deck VR rheostat naming convention. The diagnostic
now explicitly verifies a unity reference stimulus at every
point and rejects that mutation; those invalid observations
are not treated as circuit failures. The actual switched
ADC sampling load, aperture, physical control orientation
and end resistance remain unqualified.

## Checkpoint 645: isolated original step state

[Diagnostic](../../scripts/check_super_phrsr_step_state.py)
and [receipt](../../database/source-revision-audits/super-phrsr-step-state-645.json)
extract only the pinned author CC0 step_increment function
into a temporary host C fixture with mock DAC writes and
fixed-width original state types. No firmware ELF, MMIO,
startup or IRQ handler is executed. An independently written
state oracle matches all 2048 successive observations in
128 seeded 16-step traces, including synthetic uint16 wrap,
length clamps, active-low write inputs and DAC sequence order.
The mutated ring mask diverges in 1489 observations, and
wrong DAC sequence in 1931. The fixtures deliberately
challenge boundary states; actual hardware reachability,
interrupt ordering, timer/ADC timing and source-to-binary
reproducibility are not qualified.

## Checkpoint 646: exact isolated source clock events

[Diagnostic](../../scripts/check_super_phrsr_clock_events.py)
and [receipt](../../database/source-revision-audits/super-phrsr-clock-events-646.json)
extract only the pinned author TIM3 handler into a temporary
host C fixture with mocked timer status, GPIO, ADC and DAC.
The sequence step routine is replaced with a callback counter
and all buttons are released. Independent clock-event logic
matches all 960 synthetic state combinations, including
inactive IRQ, phase boundaries, external GPIO edge, previous
internal phase bit, delayed output state and rate alternatives.
The earlier source's original event ordering produces two
step callbacks in 60 synthetic combinations; no actual
hardware reachability or fault is asserted. A one-count
early-clock mutation is detected in 210 cases. No real ISR,
ADC, GPIO, timer, MMIO or firmware image is executed;
there is no hardware timing or whole-circuit qualification.

## Checkpoint 648: prevent silent reference-stimulus rewriting

The workbench AC reference wrapper historically treats bare
VR names as nominal rheostats. The CP644 experiment exposed
that explicit SPICE voltage sources such as VREF with AC/DC
were also rewritten passively. The wrapper now preserves
explicit voltage excitation keywords, retaining the ordinary
VR1 resistor convention for a bare nominal resistance.
An actual paired ngspice regression checks the explicit
reference at unity and its loaded output at one-half, as
well as the legacy rheostat divider. Explicit waveform
syntax is preserved. The CP644 diagnostic now tests a
deliberately zero excitation independently of naming, retains
the same unity-stimulus guard and reproduces its exact receipt.
This is a reference-harness correction, not a promotion of
a previously refused source or an actual circuit claim.

## Checkpoint 669: compiled static timer cadence

[Diagnostic](../../scripts/check_super_phrsr_static_timer.py)
and [receipt](../../database/source-revision-audits/super-phrsr-static-timer-669.json)
pin the original author's [archived listing](https://github.com/supersynthesis/eurorack/blob/95bfdeef4712208439dd99124231f5c0bdf0751f/Production%20Modules/PHRSR/firmware/PHRSR_V4/Debug/PHRSR_V4.list)
and match 51 selected little-endian Thumb instruction rows to
the exact CP641 archived 10,856-byte load image, including
reset/SystemInit, clock tree register settings, TIM3 setup,
ARR/PSC register writes and EGR update generation. A modified
instruction byte is refused. This is static correspondence;
no firmware has executed.

The primary [STM32F334 datasheet DS9994 Rev 9, clock tree](https://www.st.com/resource/en/datasheet/stm32f334k4.pdf#page=19)
and [RM0364 Rev 4, upcounter](https://www.st.com/resource/en/reference_manual/rm0364-stm32f334xx-advanced-armbased-32bit-mcus-stmicroelectronics.pdf#page=482)
show the HSI/PLL and divided APB1 timer path, with inclusive
zero-to-ARR counting. [RM0364 CKD](https://www.st.com/resource/en/reference_manual/rm0364-stm32f334xx-advanced-armbased-32bit-mcus-stmicroelectronics.pdf#page=524)
defines digital-filter sampling division, not a divide-by-four
counter clock. Nominal HCLK is 64 MHz, PCLK1 32 MHz,
TIM3 input 64 MHz and steady overflow cadence exactly
64,000,000/45,001 Hz (1422.190617986 Hz, 703.140625 µs).
Wrong CKD division and exclusive ARR calculations are retained
as distinct counterexamples. The .ioc 8 MHz and initial
72 MHz variable are not used as the selected timer clock.
Initial pending interrupts, actual oscillator drift, ISR
entry/time, installed firmware and physical board response
remain unqualified; no actual hardware cadence is asserted.

## Checkpoint 670: steady synthetic internal clock sequence

[Diagnostic](../../scripts/check_super_phrsr_steady_clock.py)
and [receipt](../../database/source-revision-audits/super-phrsr-steady-clock-670.json)
re-use the isolated original TIM3 handler with mock GPIO/ADC
and DAC, holding all buttons released and external GPIO high.
114,688 successive synthetic handler invocations at four
fixed ADC-code conditions match an independent integer phase
and edge-delay oracle exactly. Rates 0/1024/2048/4095 produce
3/32/120/446 step callbacks within their respective trace
lengths. The falling-bit update advances once per full
2^28 phase cycle, not each half-cycle. The nominal static
timer ratio from CP669 implies ideal steady step rates of
about 0.08477, 2.86248, 10.45157 and 38.75710 Hz.
These rates are calculated from exact nominal timer ticks,
not observed hardware clock, oscillator accuracy or ISR
timing. No actual firmware image was executed or flashed.
