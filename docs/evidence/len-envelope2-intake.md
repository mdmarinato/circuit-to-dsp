# Len Popp Dual Envelope Generator (Envelope2): original source intake

The [author's notes](https://github.com/Len42/Synth/blob/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Envelope2/README.md)
document two ADSR generators, linear/log curve selection, optional bus gate and
channel-1 to channel-2 gate normalization. These are documented features,
not independently measured envelope times or DSP behavior. The source
requires the ATmega328P firmware and +5 V in addition to ±12 V power.

At exact revision `df2c9bce0b41f2facde5b948054e239a5dcf9d07`, the original
root, both reachable sheets Main and PanelPower, PCB, project, README, BOM,
author schematic PDF, firmware sketch, runtime headers and lookup-table
generator sources/project files were retrieved and checked against the exact
Git blob identities and SHA-256. The original sketch carries a permissive
software license notice separate from the author CAD license. No original CAD,
firmware or model is copied into this repository. The sketch directly
includes two exact local headers and the external Arduino SPI library;
the original Arduino/AVR execution environment has not been emulated.

Three native sheets are reachable; 69 components, 53 nets, 228 declared
electrical contacts are represented by the literal XML inventory.
The strict schematic and board comparison both refuse the original
declared-unit/pinless-component presentation. The original board census
reports four unnumbered NPTH mechanical pads and sixteen anonymous plated
potentiometer pads. None is silently treated as an electrical connection.

Original KiCad DRC exit 5: 84 general violations (79 warnings, five errors),
19 unconnected errors, and 88 schematic parity warnings. Six checks ignored
by the project remain ignored; no additional waiver or repair was applied.

Evidence: [CP450](../../database/source-revision-audits/len-envelope2-intake-450.json)
and [CP451](../../database/source-revision-audits/len-envelope2-drc-451.json).
State remains **observed_blocked**: source and firmware reviewed, not a
compiled or timed AVR device, complete DSP or physical circuit. Next:
original firmware/runtime dependencies and exact pin/clock/lookup-table
semantics, independent actual numerical and I/O-boundary checks.

## Actual original firmware slices, independent integer and SPI checks

CP453 compiled the exact original desktop lookup generator with explicit
standard-library include prelude on Linux, regenerating all 3,330 table
entries; header bytes match after CRLF normalization only. CP454 completed
the literal 69-component/228-contact ledger and 19 mating pin pairs; six
copied topology mutations were refused. Source Timer1 CTC OCR1A=799,
/1 prescale and 16 MHz resonator imply a conditional 20 kHz compare rate;
actual AVR timing was not measured. Six BOM value/part-code conflicts
(C11/C12, R8/R9, R16/R17) remain unresolved, not guessed.

CP455 compiled exact original extracted ADSR core with bounded host I/O,
explicit word width and little-endian check. CP456 compared nine original
and fresh host scenarios with an independent fixed-width integer reference:
all 73,286 frames and 146,572 channel values matched; the wrong logarithmic
divisor control was detected. CP457 compiled the exact DAC send function
and timer/gate interrupt logic on explicitly instrumented host SPI/port
stubs. All 146,572 words matched the independent pre-increment channel
values, B then A, CS low/LDAC high for both transfers and CS high/LDAC low
on completion; swapped-channel control was detected. This is logical
host instrumentation only. AVR binary, compiler integer promotions,
actual interrupt scheduling, SPI clock/electrical timing, analog output
stage and complete physical/DSP behavior remain unqualified.

[CP453 lookup tables](../../database/source-revision-audits/len-envelope2-tables-453.json),
[CP454 topology](../../database/source-revision-audits/len-envelope2-topology-454.json),
[CP455 host core](../../database/source-revision-audits/len-envelope2-host-core-455.json),
[CP456 independent reference](../../database/source-revision-audits/len-envelope2-core-reference-456.json),
[CP457 SPI](../../database/source-revision-audits/len-envelope2-spi-457.json).

## Manufacturer-code conflict and conditional analog output

The manufacturer's [MFR ordering key](https://yageogroup.com/content/datasheet/asset/file/YAGEO-MFR_DATASHEET#page=2)
identifies the final resistance segment of the listed codes as 30 kΩ and
10 kΩ, distinct from the source values 24 kΩ and 100 kΩ.
The [KEMET MMK family article table](https://content.kemet.com/datasheets/F3294_MMK.pdf)
lists the 102 and 332 nominal capacitance codes as 1 nF and 3.3 nF at
the corresponding family voltage and housing. The exact J-tolerance
packaged item and actually installed components are not verified.
The [Microchip MCP4822 datasheet](https://ww1.microchip.com/downloads/en/DeviceDoc/20002249B.pdf#page=17)
gives the conditional nominal 2x gain conversion of 1 mV per code;
no real DAC transfer or timing measurement is available.

CP459 examined both literal and part-code-derived nominal RC interpretations
separately with a synthetic finite-gain controlled source. All six cases
missed the strict 1e-10 complex tolerance (worst 1.35e-10); the incorrect
series resistor was detected. The two interpretations differ substantially:
up to 0.839 in complex transfer at the tested 100 kΩ load. CP460 retained
the original refusal, finding 18/30 cases pass at synthetic gains
1e3–1e5 and 12/30 refuse at 1e6–1e7. This is numerical conditioning evidence,
not reason to alter a component or substitute an amplifier.

CP461 compiled the exact original timed task header, mux sequence and LED
mapping; all 4,096 nominal code-to-LED-map calls and the prescribed logical
task trace match. Caller-supplied timestamps are not physical scheduling,
ADC settling, PWM or Arduino timing.

CP462 executed a pinned, translated single-channel TI TL072 macro on the
two alternative literal networks: all 192 AC comparisons pass the stated
0.1 dB/2° diagnostic tolerance. Original vendor POLY execution refused.
CP463 exercised each of all 4,096 ideal nominal DAC voltage codes in 12
load/rail/value combinations (49,152 code observations), strictly increasing
output and worst 0.279 mV deviation from the ideal loaded gain.
CP464 connected actual original host SPI code traces to an ideal DAC drive,
with conditional 50 µs update interval and explicitly authored 1 ns ramps,
then executed the isolated translated analog output. All 24 cases and
1,008 mid-interval output comparisons pass 30 mV diagnostic tolerance;
worst 11.38 mV. This is not an actual DAC, AVR, exact packaged TL072BCP,
complete board, installed parts or physical qualification.

[CP459 alternative networks](../../database/source-revision-audits/len-envelope2-output-459.json),
[CP460 conditioning](../../database/source-revision-audits/len-envelope2-output-conditioning-460.json),
[CP461 mux/task/LED](../../database/source-revision-audits/len-envelope2-mux-tasks-461.json),
[CP462 translated AC](../../database/source-revision-audits/len-envelope2-tl072-output-462.json),
[CP463 code grid](../../database/source-revision-audits/len-envelope2-output-dc-463.json),
[CP464 conditional chain](../../database/source-revision-audits/len-envelope2-code-to-output-464.json).

### Historical AVR compile-only reconstruction (checkpoint 499)

The pinned original README specifies Arduino IDE 1.8.18. The official
[1.8.18 bundled manifest](https://raw.githubusercontent.com/arduino/Arduino/1.8.18/hardware/package_index_bundled.json)
binds AVR Boards 1.8.3 and avr-gcc 7.3.0-atmel3.6.1-arduino7 for Linux;
the author's [programming guide](https://lenp.net/synth/firmware-programming)
allows an ATmega328P Uno or Duemilanove/Diecimila. This is one documented
Uno/16 MHz reconstruction, not the author's exact installed dependency
receipt or binary. The diagnostic
[`check_len_envelope2_avr_build.py`](../../scripts/check_len_envelope2_avr_build.py)
verifies the original source and official archive hashes before replaying
the selected core's build recipes with the original sketch unchanged
(`-include Arduino.h` replaces the IDE include injection). It is not an
execution of the original Arduino IDE's preprocessor.

Two isolated builds generated identical loadable Intel HEX bytes
(SHA-256 `c9b20cbebb2ab322eae53c38df336833aa60d1fe45a068585f4ed29c717a2099`).
The debug-bearing ELF hashes differ between builds and are recorded, not
promised reproducible. Section sizes: 13,486 bytes text, 126 data, 274 BSS;
13,612 bytes program storage and 400 bytes static RAM within Uno limits.
The first exact ELF remains an external local artifact for a subsequent
emulator diagnostic; no source or firmware binary is redistributed.
The [compile-only receipt](../../database/source-revision-audits/len-envelope2-avr-build-499.json)
does not certify timer or SPI timing, execution, physical fidelity, or
whole-circuit DSP. No source catalog qualification changes.

### Exact reconstructed AVR idle peripheral observations (checkpoint 500)

The first CP499 ELF was loaded without editing firmware into simavr v1.8
at its pinned revision, with 16 MHz clock and 5 V synthetic references,
both gate pins low, both curve pins high, and fixed synthetic ADC values.
The [probe](../../scripts/check_len_envelope2_avr_idle.py) refuses mismatched
ELF and simulator library bytes. Two actual executions gave the same
trace hash, not a physical acquisition. 1,991 complete idle Timer1 ISR frames
produced 7,964 SPI bytes, always command word 0x9000 then 0x1000 with two CS
assertions and LDAC held high until both commands completed. A startup
pending event at cycle 3,246 preceded the first complete ISR at 7,561.

SPCR 80, SPSR 1, TCCR1A 0, TCCR1B 9 and OCR1A 799 were observed. Thus
the core configures nominal SPI clock 8 MHz (CPU/2, MSB-first, mode 0)
rather than the requested 20 MHz. Timer1 compare callback intervals vary
797–803 simulated cycles, mean exactly 800 cycles; pending-to-ISR latency
0–100 cycles, idle ISR duration 260 cycles. These are emulator callback
observations; neither physical SPI clock edges nor active envelope timing
were measured. Replayed trace mutations of word order and timer compare
were refused. The [receipt](../../database/source-revision-audits/len-envelope2-avr-idle-500.json)
preserves the startup event and excludes physical or complete DSP
qualification. Next: mux-aware control voltages and gate transitions
against independent integer reference, after binding actual ADC codes.

### Emulated shared ADC mux and actual parameter RAM (checkpoint 501)

The [mux harness](../../scripts/check_len_envelope2_avr_mux.py) runs the
same pinned ELF and simulator, with synthetic 5 V reference and separate
ADC4/5 inputs selected by actual PB1 output. Three complete 50 ms control
tasks, six mux transitions and 24 ADC register observations give
lane 1 [20,40,204,409] and lane 2 [61,81,613,818] for attack, decay,
sustain and release. The two curve pins are high/low respectively.
The simulated ADC mapping truncates mV*1023/5000 in this scenario; this
does not establish physical ADC accuracy or firmware read instant.

Exact ELF symbol/size inspection (`avr-nm -S`, envelope1 0x800270,
envelope2 0x800250, each 32 bytes) and `avr-objdump --dwarf=info`
(`ADSREnvelope` members attack/decay/sustain/release/log offsets
0/4/8/10/14) bind actual final RAM. The independent integer reference
predicts [902416,412832,816,5294,0] and [245949,42159,2452,39,1];
both match actual RAM, including constant input-pin identities and idle
state. The actual alternate harness run swaps only the shared ADC4/5
stimulus and produces different sustain/release parameters, refusing it
as original routing. Two unmodified harness executions match exactly.
The [receipt](../../database/source-revision-audits/len-envelope2-avr-mux-501.json)
does not establish active ADSR frames, electrical CD4016 behavior,
physical accuracy or whole-circuit DSP qualification.

### Emulated active firmware SPI/reference comparison (checkpoint 502)

The [active harness](../../scripts/check_len_envelope2_avr_active.py)
applies six actual D2/D3 gate transitions after two complete control tasks
with CP501's bound ADC stimuli. Linear and logarithmic lanes, overlapping
gates, release, and lane-1 retrigger are exercised. Independent integer
reference events are aligned to actual gate ISR completion and timer ISR
output-before-increment ordering, not the ideal scheduled sample clock.

Across 4,990 complete ISR frames, all 9,980 lane comparisons agree
exactly; 2,498 frames have active output. Swapping the lanes changes
2,498 frames; shifting reference by one timer frame changes 1,145.
The fixed observation bound stops within an additional timer ISR:
both SPI words 0x9000 and 0x19e4 match but this ISR is expressly excluded
from the complete-frame count. Observed timer ISR entry intervals
590–1,221 cycles and durations 260–754 cycles; gate drive-to-entry
latencies 2, 191, 4, 494, 2 and 379 cycles. These emulator observations
are separated from ideal timer period of 800 cycles; do not treat the
callback trace as physical timing or evidence of a glitch-free DAC.
32 ADC register events retain identical per-task input values. Two
executions match byte for byte. The
[receipt](../../database/source-revision-audits/len-envelope2-avr-active-502.json)
does not qualify full release completion of both lanes, electrical
SCK edges, physical DAC output or complete circuit DSP.

### Disjoint AVR active holdout and full release endpoint (checkpoint 503)

The [holdout](../../scripts/check_len_envelope2_avr_holdout.py) uses the
same exact executable, different control voltages, reversed linear/log
roles, and six disjoint gate edges. Both release tails finish. All 4,991
complete frames / 9,982 lane values match the independent integer
reference, including 640 active frames. Both exact AVR RAM states and
outputs end at zero/off, matching the independent model. Reversed lanes
change 640 frames, one-frame shift changes 308. The generalized parser
also reproduced the CP502 receipt byte-for-byte.

Timer ISR entry spacing ranges 691–910 emulated cycles; duration
260–868 cycles. The observed 868-cycle duration exceeds the nominal
800-cycle timer period, so deadline qualification is explicitly withheld
even though the observed code sequence agrees. Gate entry latencies
166, 350, 206, 418, 178 and 192 cycles are distinct from model sample
ordering. No physical SCK edge observation or hardware fidelity claim.
[Exact receipt](../../database/source-revision-audits/len-envelope2-avr-holdout-503.json).

### Deadline refusal attribution on identical AVR holdout (checkpoint 504)

A [single extra pending-IRQ observer](../../scripts/check_len_envelope2_avr_deadline.py)
in the CP503 harness leaves its existing trace byte-identical after
filtering the added observation lines. Two executions repeat exactly.
There are 4,991 pending/start/end Timer1 callbacks after the startup
pending event (cycle 3,246). 208 pending callbacks have nonzero delay to
ISR entry, up to 110 cycles. One timer ISR at cycles 2,011,563–2,012,431
lasts 868 cycles; next compare pending at 2,012,362 precedes its exit,
and next ISR starts 75 cycles after pending. Two further pending
callbacks overlap actual gate ISR execution (lane 0), with delays 110
and 97 cycles. Equal callback counts do not prove absence of missed
hardware interrupts; no physical timing or all-deadline qualification
is asserted. The [receipt](../../database/source-revision-audits/len-envelope2-avr-deadline-504.json)
retains the timing refusal without changing the sketch or relaxing
the independent code-equality observations.

### Sequential dynamic sustain control and exact RAM boundaries (checkpoint 505)

The [dynamic probe](../../scripts/check_len_envelope2_avr_dynamic.py)
changes only synthetic sustain stimuli at cycle 2,200,000: lane 1
3,500→1,500 mV and lane 2 750→3,000 mV. Both lanes are in sustain
while the subsequent 50 ms control task reads them in order. The exact
AVR timer entry snapshots first show lane 1 changed at cycle 2,413,961
(frame 517 of the compared window) and lane 2 at 2,415,561 (frame 519).
The new independently calculated sustain codes are 1,224 and 2,452.

In the bounded active window from cycle 2,000,000, 2,500 complete frames
give 5,000 exact SPI lane comparisons and 10,000 exact entry/exit
RAM state vectors (90,000 scalar field comparisons). The reference
uses the bound control values at observed timer entry and the six
actual gate ISR completions, never the measured phase, output or
position as reference state. The simultaneous-update mutant differs
in two frames. Four control tasks (32 ADC register observations)
retain the expected mux routes and quantization. No torn sustain
was observed at the compared boundaries; that does not certify all
individual parameter writes as atomic. Two actual runs repeat exactly.
[Exact receipt](../../database/source-revision-audits/len-envelope2-avr-dynamic-505.json).
No physical hardware or full deadline equivalence claim.

### Nonuniform emulated LDAC-to-isolated-output replay (checkpoint 506)

The [replay](../../scripts/check_len_envelope2_avr_to_output.py) revalidates
the exact CP503 full trace against its independent integer model, then
uses observed LDAC callback times over frames 2,477–3,278 inclusive.
The 802 latch events include idle guards, with intervals of 691–910
cycles at the configured 16 MHz. The authored ideal DAC scale (1 mV/code)
and 1 ns ramp remain a conditional excitation, not the electrical
MCP4822 output or actual SCK/LDAC timing. Both conflicting RC value
interpretations, three explicit loads and two lanes were simulated
through the isolated translated TL072 at ±12 V. All 12 cases / 9,612
mid-interval observations meet the existing 30 mV ideal-reference
limit; worst observed output deviation 2.035 mV. Replacing actual
nonuniform callback times with a uniform 50 µs grid changes the
independent ideal response by up to 19.287 mV on the same sampling
grid; this detects the timing assumption numerically, not a breach of
the 30 mV acceptance limit. The independent nonuniform solution also
reproduces the earlier uniform-grid analytical solver. [Receipt](../../database/source-revision-audits/len-envelope2-avr-to-output-506.json).
No DAC electrical transfer, installed parts, deadlines or complete
hardware/DSP qualification.
