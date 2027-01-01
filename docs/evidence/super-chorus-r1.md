# Super Synthesis CHORUS Rev1: original source intake

The [original production project](https://github.com/supersynthesis/eurorack/tree/95bfdeef4712208439dd99124231f5c0bdf0751f/Production%20Modules/CHORUS)
is pinned to commit 95bfdeef4712208439dd99124231f5c0bdf0751f.
The author's root and production README state CC0 for the original
project; separate third-party dependencies retain their own rights.
Twenty-nine selected original assets have both SHA-256 and exact Git
blob SHA-1 recorded. The native Rev1 schematic is a DipTrace DTSCH
binary and Rev1 board a DTBOARD binary, not a parsed logical graph.
There is no author PDF in this selected project revision.

The JLC BOM identifies STM32G431KBU3 and the Cube project identifies
STM32G431KBUx. The archived CHORUS_2024.elf is an ARM EABI5 hard-float
executable, entry 0x08002a95; it has not been executed or flashed.
The selected source files include original control, audio tick,
delay interpolation, filters, lookup tables and peripheral
configuration. That does not establish source-to-binary
reproducibility, complete firmware, or physical behavior.

Actual native schematic graph and conversion attempts return
HTTP 415, preserving the unsupported source boundary. Without a
verified native pin/net export and complete original topology,
no whole circuit DSP or physical qualification is claimed.

CP800: the original Rev1 BOM and placement each contain
66 distinct matching designators, 55 bottom and 11 top.
All placement centers lie within the original, independently
parsed closed Gerber outline (approximately 10–39 mm by
10–110 mm). The archive's ten exact members and drill tool
diameters are recorded. Renamed, duplicate and outside-board
placement controls are detected. The same Rev1 filename
is not proof of an actual manufactured batch, copper
connectivity or native schematic-to-board pin correspondence.

CP801: original C and Cube IOC agree on the nominal
48 MHz timer clock (16 MHz HSI, PLL M=1/N=12/R=4).
TIM2 PSC=0/ARR=960 gives 48,000,000/961 nominal update
events/s (~49,947.97); TIM3 PSC=0/ARR=6400 gives
48,000,000/6401 (~7,498.83). The handlers call the audio
and control ticks respectively; ADC2 and ADC1 use their
respective timer triggers. In contrast the original filter
and smoothing declarations are 53,333 and 53,000 Hz;
the fixed LFO phase coefficient 42,949.6710 implies a
conditional phase-rate scale of about 0.49948 times the
parameter at the nominal TIM2 rate. The 15,000-sample
buffer spans 0.3003125 s under that conditional rate.
A changed ARR is refused against the IOC. These are
source-derived timing relationships, not measured
oscillator/interrupt rates or MCU execution.

CP802: independent bounded ELF32 section and symbol parsing
locates two original read-only table objects. All 1,024 uint16
sine entries and all 1,024 binary32 exponential entries
exactly match the archived ELF bytes. Crucially, the C source
supplies only 1,021 explicit exponential initializers; C
implicitly zero-fills the final three entries, and those
zeros are present in the original ELF rather than being
invented or silently completed. Byte mutations and a
truncated ELF are rejected. Table identity is not proof
of entire executable reproducibility or MCU execution.

CP803: actual unmodified original C control functions are
compiled in a HAL-free host with explicitly recorded
minimal header and driver. For 1,024 control ticks
at each of 1,024 possible indices, both LFO rate and
amount exactly match an independent binary32 recurrence,
including three zero outputs at indices 1021–1023 and
the single downward transition 1020→1021. Index 1020
reaches 74.5610657 rate and 14,911.2285 amount; the
archived source ISR's right shift maps raw 12-bit ADC
codes 4084–4095 to the three zero entries. Actual slider
voltage/ADC span, timing and physical tracking are
unqualified. No table entries are corrected.

CP804: actual unmodified interpolation source is
compiled in an isolated host using a 15,000-sample
deterministic integer buffer. Of 2,080 exact fractional
positions tested against independent cyclic interpolation,
2,070 match and ten last-to-first fractional positions
are refused (up to 1,404.375 sample counts). A separately
labelled hypothetical wrap-condition change passes all
2,080 without modifying the original source. All ten
original mismatches and both traces remain explicit in
the lossless receipt. This is not a change to archived
firmware or a physical-device reproduction.

CP805: the unmodified source signal route (two input SVFs,
buffer, LFO, smoothing, feedback and interpolation)
is replayed in a HAL-free native host. Four extended
engineering-signal/control fixtures span 16,200 frames
each and one ring-buffer wrap per case. All eight
observations per frame match an independent explicit
binary32 source-operation reference exactly (518,400
scalar comparisons). At top control index 1023 the
phase remains zero; the other profiles advance. The
reference intentionally preserves the original wrap
condition and ten prior mathematical-cyclic refusals,
not a hypothetical correction. Control ticks follow a
synthetic nominal 961/6401 scheduling ratio, not an
STM32 interrupt trace. Hardware ADC/DAC, fitted circuitry,
real-time latency and whole-module fidelity are not
qualified.

CP806: five additional exact debug-archive identities are
reviewed. CHORUS_2024.elf and the project's Debug
chorus_G431.elf are byte-identical (1,528,356 bytes).
Their 32,888-byte contiguous ELF flash load image is
**not** the same as the separately archived 32,660-byte
chorus_G431.bin, with 26,602 overlapping differing
byte positions. Which binary was installed remains
unknown. The archived disassembly's 39 lerp_int16
instruction rows match the ELF load bytes; the fused
multiply-add instruction is witnessed and an opcode
mutation rejected. The native archive discrepancy is
retained, not resolved by choosing a binary arbitrarily.

CP807: actual isolated archived ELF lerp_int16 machine
instructions are executed in Unicorn 2.1.4 (Cortex-M4
Thumb hard-float) with bounded executable page, read-only
buffer and separate writable stack. All 2,080 positions
match the separately compiled unmodified source host,
including the same ten cyclic-interpolation refusals
(1,404.375 sample counts worst). Exact repeat and
strict return/instruction guard verified (35 maximum
instructions observed). This does not boot the firmware,
execute peripherals or identify a physical installed
binary. The prior nonmatching BIN is not substituted.
For the optional source-backed emulation workflow,
install the pinned dependency in `requirements-emulation.txt`
and provide the exact original author assets.

CP808: actual archived Cortex-M4 control function uses
a delay smoothing coefficient of 0.01 (ELF literal at
0x080020c4); the current original C source declares
0.5. Both separate independent binary32 references,
fused for actual ELF and non-fused for source host,
match all 216 respective observations. Only 155/216
source-versus-ELF values agree bitwise; 42 of 54 delay
observations differ, maximum 0.850611 normalized units.
For full delay at the first tick, the actual ELF gives
0.00999023 while source gives 0.49951172. This is
an actual machine-code/source divergence, not a
tolerance adjustment or physical knob tracking result.

CP809: the archived ELF's isolated original init, control
and DSP tick functions are executed under bounded
Cortex-M4 CPU emulation, with no main boot or peripheral
execution. Across identical four engineering fixtures,
16,200 frames and eight observations each, the archived
ELF and independently compiled original source host
agree in 309,779/518,400 exact scalars; 208,621 differ
and no complete profile is bitwise identical. Worst
output difference is 526.573 sample counts. Index
progress equals across all cases and the top-index
LFO phase remains zero in both. Exact independent
repeat within each archived run was verified. The
source-versus-archive delay-coefficient divergence and
fused arithmetic are retained as independent constraints.
No physical ADC/DAC or whole module fidelity is claimed.

CP810: an independent archived operation-order reference
uses the actual ELF literal pool, fused binary32
operation boundaries and the archived 0.01 delay control
coefficient. All 518,400 observations exactly match
the four isolated archived ELF profiles, preserving the
original wrap condition and actual table zeros. This
does not erase the earlier 208,621 source-versus-ELF
refusals or ten mathematical-cyclic refusals, and it
does not model the fitted analog signal chain.

CP811: six novel held-out control configurations and
30,500 engineering frames each independently exercise
full signed ADC count range, two buffer wraps, a
pseudo-random electrical stimulus, alternating levels
and silence. All 1,464,000 archived-operation observations
and 183,000 separately derived ISR numeric DAC codes
match bit-for-bit/count-for-count. 6,343 archived output
frames reach the documented clamp. These are code
domain comparisons; no actual DAC register timing,
analog interface, physical tolerance or original
installed binary identity is qualified.

CP812: an independently generated portable C++20
archived-operation diagnostic uses explicit binary32
and `std::fma`, not unmodified current source firmware.
All 1,464,000 held-out observations and six full binary
traces match actual isolated archived Cortex-M4 DSP
execution. Exact coefficient literals are generated
from pinned table/source and ELF evidence. Repeated
host traces are identical and invalid input refused.
A native plugin/ABI, real-time callback and fitted
analog chain remain unqualified.

CP813: a separate portable JavaScript diagnostic runs
the archived operation order with explicit binary32
rounding at the tested operation boundaries. All
1,464,000 held-out observations and all six binary
traces are identical to both actual archived ELF
CPU execution and the native portable candidate.
Input scope and replay guards are exercised. This is
a Node host diagnostic, not a browser callback,
Vult compiler, or physical module qualification.

CP815: the exact ST STM32G431KB datasheet (DS12589
Rev 6, figure 5 and pin table) corroborates eight
firmware-configured UFQFPN32 candidate GPIO/analog
package locations. ADC2 input PA0 is candidate pin 5,
ADC1 PA2 pin 7, DAC1 channels PA4/PA5 pins 9/10,
MUX C/B/A PA6/PA7/PB0 pins 11/12/13 and TIM1 CH1
PA8 pin 18. The reviewed source initializes DAC2 to
2047, while the audio TIM2 handler updates DAC1 channel
1; the actual physical DAC2 function and all native
board connectivity remain unknown. This is not inferred
PCB net numbering.

CP816: actual archived ADC1 completion callback and
GPIO-write function execute in a bounded Cortex-M4
emulator with synthetic memory-mapped GPIO registers.
The source declares five channel-array elements, then
increments an index and checks `>5`, not `>=5`.
The actual archive cycles through six address states.
Across 24 callbacks four stores are outside the
declared 10-byte array: index 5 targets adjacent
ADC1_raw_data at 0x20000086, which happens to contain
the same raw value in these archived traces. The
non-ADC1 test has no writes. Original source undefined
array access and synthetic address selection are
recorded, not altered or interpreted as a measured
analog mux settling behavior.

CP817: isolated archived TIM3 handler runs with a
synthetic timer-register page, raw ADC snapshots and
forced previous LFO values. All 80 cases match the
independent control calculation: 20 active only
when both update flag and enable are set, 60 inactive.
The captured call parameters confirm the actual index
ordering and four right-shifted 10-bit values, while
delay CV remains unshifted. Five synthetic CCR1 writes
exceed authored TIM1 ARR=4096, including forced
14911.2285 previous LFO output. No physical timer
flag-clearing semantics, PWM duty, mux settling,
actual interrupt sequence or hardware are certified.
