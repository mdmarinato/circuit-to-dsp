# Super Synthesis ROOM Rev1: selected original source intake

The [original production project](https://github.com/supersynthesis/eurorack/tree/95bfdeef4712208439dd99124231f5c0bdf0751f/Production%20Modules/ROOM)
is pinned to upstream revision 95bfdeef4712208439dd99124231f5c0bdf0751f.
The original root and production README identify CC0 for
the author's own information; separate third-party
libraries retain their respective licenses. Forty-one
selected original design and firmware files are identified
by exact SHA-256 and Git blob SHA-1. The author native
schematic/board are binary DipTrace DTSCH/DTBOARD, not
a parsed logical graph.

BOM target STM32G431KBU3 and Cube project STM32G431KBUx
are recorded separately. The archive includes the
ROOM_2024.elf and debug counterpart, and a separately
named binary and listing. The identified ELF32 ARM
hard-float entry is 0x08000e81. The original source
contains a shared-delay allpass/reverb signal route
with feedback and modulation, but this intake is not
source-to-binary correspondence or MCU execution.

Actual native graph/convert requests both refuse HTTP
415. No original native pin/net export or whole-circuit
DSP and physical qualification is claimed.

CP819: original ROOM Rev1 BOM and XY data have
52/52 matching unique designators (44 bottom, 8 top).
All placement centers lie inside the exact Gerber outline
(approximately 10–39 mm × 10–110 mm). The ROOM Rev1 ZIP
contains board layer filenames labelled **plate_REV1**,
including plate_REV1.GKO; this difference is retained
and actual manufacturing batch identity is not inferred.
Three renamed, duplicated and out-of-outline controls
are detected. This is not a PCB pin/net match.

CP820: exact archived ROOM_2024.elf and its debug
counterpart are duplicate byte-for-byte (1,374,328 bytes).
The 19,184-byte load payload differs from the separate
19,548-byte Reverb.bin with 17,130 differing overlapping
positions. The fitted binary is unknown. A bounded
original listing comparison verifies 194 original
instruction/literal rows in shared_modulated_allpass
and sandbox_tick. Mutation of an original opcode is
detected. The selected functions are in a section named
.ccmram but the archived virtual addresses here are in
flash; do not infer a measured RAM execution cadence
or hardware timing. No MCU execution yet.

CP821: actual isolated archived shared_modulated_allpass
runs inside bounded Cortex-M4 CPU emulation. Seven
original delay constants, four ring positions, five
hypothetical modulation fractions, three engineering
inputs and four refused-domain controls yield 424/424
matches versus the independent fused-operation
reference. All four refused cases return without a
ring/state write; supported cases agree on output,
new write position and stored sample. Maximum 61
instructions observed under the bounded function
execution. This is an isolated allpass operation, not
a complete reverb, boot or physical analog claim.

CP822: the unmodified original ROOM shared-allpass C
source is compiled in an isolated HAL-free host using
the exact declared 32 kHz scale. All 423 supported or
positive guarded cases match the independent non-fused
reference; 417/423 match the actual archived fused
function exactly. Six last-bit output differences
remain (maximum 0.0001220703125 sample counts), while
integer stored values and write positions agree in
all 423. The negative-fraction source case is not run
because the C source performs a conversion before
checking the guard; the prior archived no-write
refusal is retained separately. No physical effect
or whole reverb equivalence is claimed.

## Nominal clock and ADC configuration (CP823)

[Receipt](../../database/source-revision-audits/super-room-clock-823.json)
and [replay](../../scripts/check_super_room_clock.py) record HSI 16 MHz,
PLL M/N/R 1/14/4, nominal timer clock 56 MHz, TIM2 32,921.8107 Hz and
TIM3 6,999.1251 Hz. These differ from authored 32 kHz sample and 53 kHz
smoother constants. The archived LFO literal 80531.140625 matches the
source coefficient at binary32 precision; the conditional parameter
ratio is 0.6172878 at the declared timer configuration. ADC1 is ten-bit,
ADC2 twelve-bit, and the authored signal centering is 2047 counts.
These are source/IOC/ELF observations, not measurements of actual clocks,
interrupt latency, analog input range or board behavior.

## Exact archived lookup tables (CP824)

[Receipt](../../database/source-revision-audits/super-room-elf-tables-824.json)
and [replay](../../scripts/check_super_room_elf_tables.py) compare all
2,048 entries of the original sine and exponential lookup objects with
the archived ELF. Every entry matches, including three implicitly zero
exponential entries (indices 1021–1023). The original ten-bit size
mapping spans indices 102–1022 and raw codes 1022–1023 map to zero;
the HP/LP raw codes 1021–1023 map to zero. This is the original authored
mapping, not a corrected table or a measured knob range. Mutation of
the final table bytes was detected.

## Archived control function (CP825)

[Receipt](../../database/source-revision-audits/super-room-arm-controls-825.json)
and [replay](../../scripts/check_super_room_arm_controls.py) exercise
the exact archived control function and its two filter-coefficient
setters in bounded Cortex-M4 emulation. Nine ten-bit profiles, 1,024
iterations per profile, six observation instants and six state fields
yield 324/324 bit-exact comparisons to the independent fused reference.
Eight observed LP values reached the original clamp. At most 69
instructions executed per invocation, with writes restricted to the
six observed fields and stack frame. No ADC peripheral, physical
filter, full firmware boot or real-time callback is qualified.

## Archived ADC callback boundary (CP826)

[Receipt](../../database/source-revision-audits/super-room-arm-mux-826.json)
and [replay](../../scripts/check_super_room_arm_mux.py) use the archived
ADC1 callback and its GPIO writer with synthetic memory, starting
independently from each of four legal multiplexer states. All 96
callbacks stored into the original eight-byte channel array, advanced
the expected four-state sequence and generated the expected GPIO
register writes. Both array canaries remained unchanged; the ADC2
callback argument produced no writes. Unlike the distinct CHORUS
archive, no out-of-bounds store occurred within this tested ROOM
domain. The actual analog mux, acquisition settling and electrical
pin mapping remain unqualified.

## Archived LFO state and return boundary (CP828)

[Receipt](../../database/source-revision-audits/super-room-arm-lfo-828.json)
and [replay](../../scripts/check_super_room_arm_lfo.py) exercise the
actual archived Cortex-M4 LFO function using the four authored
frequency arguments plus forced wrap, modulation and zero-rate cases.
All 16,384 frames match the independent raw lookup, output, increment,
phase and unsigned return reference bit-for-bit (two observed wraps).
The archived unsigned floating-point conversion returns zero at
exactly -1, which occurred in 2,149 frames of the scoped probes;
the corresponding C source conversion is outside the unsigned
representable range and was not executed as C. Neither synthetic
modulation boundary cases nor instruction counts establish actual
clock timing, analog LFO behavior, or a complete reverb implementation.

## Archived shared-delay index cycle (CP829)

[Receipt](../../database/source-revision-audits/super-room-arm-ring-829.json)
and [replay](../../scripts/check_super_room_arm_ring.py) isolate the
archived initialization and tick functions. Four seeded legal initial
states each traverse all 15,000 ring indexes. All 60,000 write/index
frames match the independent integer reference with four wraps.
Initialization sets the pointer, size, scale and delay accumulator
but preserves the incoming write/index fields; it does not clear
the ring. The seeded synthetic ring remained byte-identical.
This does not establish full firmware startup, audio timing or
physical continuity.

## Archived SVF finite recurrence (CP830)

[Receipt](../../database/source-revision-audits/super-room-arm-svf-830.json)
and [replay](../../scripts/check_super_room_arm_svf.py) isolate the
archived SVF initialization and tick functions across nine frequency/Q
profiles (authored values plus forced boundaries), three finite input
sequences and 64 frames per sequence. All 1,728 frames (eight state
fields) match the independent fused, reordered archived recurrence;
only 1,132 match the separately evaluated non-fused source formula.
No source host was executed for this comparison. The forced Q=0.5
near-clamp profiles exhibit state growth above 10^15 counts in this
finite probe. This result is intentionally not a stability
qualification, not a measurement of an analog filter, and not a
full reverb-chain test.

## Original C SVF host (CP831)

[Receipt](../../database/source-revision-audits/super-room-source-svf-831.json)
and [replay](../../scripts/check_super_room_source_svf.py) compile the
original C filter and interpolation files unchanged, using a limited
host header with the authored 32 kHz constant and floating-point
contraction disabled. All 27 initializations and 1,728 eight-field
frames match the independent source recurrence exactly. Only 1,132
frames match the separately validated archived fused recurrence
(CP830); the two numerical paths remain distinct. The finite forced
growth probes do not qualify either path for stability, full module
behavior or physical fidelity.

## Archived sandbox initialization (CP832)

[Receipt](../../database/source-revision-audits/super-room-arm-init-832.json)
and [replay](../../scripts/check_super_room_arm_init.py) load the exact
archived ELF initialized data and zeroed synthetic RAM without booting
the firmware. The original seven delay values sum to 404.960998535 ms;
the actual sandbox initializer returns after 177 instructions and
matches all seven filter initializations and delay-manager fields.
Separate forced RAM test values totaling 468.75 ms return, while
469 ms reaches the original non-returning guard, stopped at the
500-instruction bound. These forced tests are not changes to the
original source; no clocks, peripherals or physical board ran.

## Archived bounded signal chain (CP833)

[Receipt](../../database/source-revision-audits/super-room-arm-signal-833.json)
and [replay](../../scripts/check_super_room_arm_signal.py) execute the
archived sandbox initializer and actual sandbox signal function, including
four LFOs, seven modulated allpass writes per sample, shared ring,
two feedback SVFs, feedback state, noise smoother and output clamp.
With three explicitly imposed fixed conditioned-control profiles,
synthetic impulse/pulse/zero-size inputs and injected noise values,
all 38,048 frames match the independent fused recurrence byte-for-byte:
output, coefficients and filter states, LFO states, ring indexes and
each of the seven ring writes. Each final 30,000-byte ring also matches
exactly. Two traces extend beyond the full 15,000-sample ring cycle.
No output clipped in these scoped probes. This is actual archived
DSP function execution, not firmware boot, ADC knob mapping, physical
I/O or real-time performance qualification.

## Archived signal with changing raw controls (CP834)

[Receipt](../../database/source-revision-audits/super-room-arm-dynamic-834.json)
and [replay](../../scripts/check_super_room_arm_dynamic.py) extend CP833
with the actual archived control function and two changing raw ten-bit
profiles. The synthetic schedule calls the control function every five
audio samples and changes raw profiles every 3,000 samples, including
the original tail-table zero codes. All 5,239 control/feedback
coefficient updates and all 26,192 signal frames match the independent
binary32 fused reference, with bit-identical final rings. The fixed
CP833 receipt remains byte-identical with this extension. No timer
interrupt phase, physical ADC values or real-time behavior is qualified;
the imposed schedule is not the original hardware timing.

## Portable C++ candidate (CP835)

[Receipt](../../database/source-revision-audits/super-room-portable-cpp-835.json)
and [replay](../../scripts/check_super_room_portable_cpp.py) compile a
portable C++20 candidate using explicit binary32 operations and
`std::fma`, with contraction disabled for other expressions. Lookup
tables and initialized delay values are taken from the pinned source
and archived ELF. All five fixed and dynamic CP833/CP834 traces match
the actual archived hashes, covering 64,240 complete signal frames
and five final 30,000-byte rings. Candidate replay was byte-identical
in two host process executions. The isolated candidate is not a
compiled Vult, hosted plugin, hardware or real-time qualification.

## Portable JavaScript candidate (CP836)

[Receipt](../../database/source-revision-audits/super-room-portable-js-836.json)
and [replay](../../scripts/check_super_room_portable_js.py) execute a
separate Node.js candidate with explicit binary32 rounding. It matches
all five archived CP833/CP834 complete trace hashes (64,240 frames) and
all five final ring hashes, including the dynamic raw-control schedule.
Two independent host executions returned identical data for each
profile. The observed equivalence is limited to these synthetic
profiles and archived DSP paths: no Vult, browser audio callback,
plugin ABI, hardware timing or physical qualification is claimed.

## Archived TIM2 handler and DAC holding-register writes (CP837)

[Receipt](../../database/source-revision-audits/super-room-arm-tim2-837.json)
and [replay](../../scripts/check_super_room_arm_tim2.py) execute the
original archived TIM2 handler, actual sandbox function and DAC
writer with synthetic timer, DWT and DAC pages. All 4,096 calls match
the independently expected flag/enable gating and fixed synthetic
counter values; 1,024 active callbacks produce the expected integer
DAC holding-register code and observed sandbox state, while 3,072
inactive callbacks produce no DAC or ring stores. The final ring
matches and observed DAC codes span 2012–2078. Synthetic DWT reads
are held at the imposed count during each callback, not measured
hardware cycle or audio latency. No peripheral or physical electrical
behavior is qualified.
