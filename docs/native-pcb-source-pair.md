# Original schematic-to-PCB declared net comparison

An original source can be checked against an independent representation of the
same revision: the board designer's declared pad assignments. This is not
trace continuity, DRC, physical equivalence, or a numerical DSP result.

The pinned [Len Popp Buffered Multiple](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Buff-Mult)
provides both schematic and PCB. Its README identifies a two-channel 1:3
buffered multiple with input normalisation and dual LEDs. Original KiCad
bytes and git blobs were checked, exported with KiCad 10.0.8, and compared
by exact component reference, raw value and numbered pad/net assignments.

The [comparison receipt](../database/source-revision-audits/len-buff-mult-188.json)
reports 32 schematic components, 27 nets and 124 contact identities.
All 124 identities match PCB pads by declared net name, and all 31
electrical footprint values agree. A1 is an explicitly excluded power
cable symbol, with no electrical placed-unit pins; four board graphics
have no pads. These are reported separately, never silently counted as
electrical components. Each remaining declared active-unit pin occurs in
the exported XML and every XML contact has a declared unit pin.

Controls on temporary PCB copies changed only J6.T's assigned net from
OUT-2-1 to GND, and separately changed its footprint value. Both
differences were detected rather than reconciled. The limited comparator
handles numeric net-code/name KiCad board declarations; unsupported or
contradictory syntax refuses. Duplicate pad identities are reported and
conflicting net assignments refuse. It does not inspect actual copper
tracks or infer contact closure. No original board or schematic is
redistributed. Author's project README specifies CC BY 4.0.

The TL074 feedback circuits, two LEDs, power system, connector mating,
and actual output loading still require an independently qualified signal
model and physical reference. No DSP is promoted from this logical match.

```sh
python scripts/check_native_pcb_pair.py \
  --schematic /path/to/Buff-Mult.kicad_sch \
  --pcb /path/to/Buff-Mult.kicad_pcb \
  --schematic-sha256 4e309f8501609a8219da2a83215dc03c802bcfd03a97712a8ae7f278aebadd9a \
  --pcb-sha256 7f4515b0833e16c919faecb7ea4c5a621ea4d0d25f96b3eb93d854ca8432fc36
python -m unittest tests.test_native_pcb_pair
```

## Copper routing diagnostic, distinct from matching pad assignments

A KiCad 10.0.8 DRC was run on temporary snapshots of both original Len Popp
schematic/PCB/project-config trios (all files pinned and verified). The
[diagnostic receipt](../database/source-revision-audits/len-board-drc-189.json)
preserves counts, ignored check types and severity without copying artwork.
No original file was changed, no repair or fabrication action was taken.

| Original board | General issues | Unconnected items | Schematic parity issues |
| --- | ---: | ---: | ---: |
| Buffered Multiple | 66 warnings | 13 errors | 35 warnings |
| Passive Attenuator | 27 (3 errors, 24 warnings) | 0 | 5 warnings |

The 13 Buffered Multiple reported disconnected net labels exactly match the
declared net assignments of the two mating 13-pin connectors J9 and J10.
All 13 corresponding pin labels agree. This is consistent with separate
board sections, not independent proof of correct mating or continuity.
The issues remain recorded, never waived by the comparison.

The Passive Attenuator also matches all five values and twelve PCB pad
identities exactly. A temporary control deleted its sole track segment on
Net-(J1-PadT): the *declared* PCB pad assignments still matched all twelve
schematic contacts, but DRC now reported one unconnected item on that net.
This is an actual negative control proving that pad equality is insufficient
even for a simple passive device. Original DRC found no unconnected items,
but both original boards returned a nonzero violation status; no DRC or
physical certificate is inferred.

The local `scripts/check_native_board_drc.py` entry point requires a
three-file SHA-256 manifest, snapshots only those bytes, selects all
severities and schematic parity, and keeps the nonzero violation result.

## Manufacturer TL074 signal-branch diagnostic

The [official TL074 product page](https://www.ti.com/product/TL074)
links [SLOJ068](https://www.ti.com/lit/zip/SLOJ068), whose single TL074.301
entry is a five-terminal **single-amplifier** PSpice macromodel specifying
nominal ±15 V. The original Buffered Multiple supplies ±12 V and uses
six remote-sense followers with 270 Ω series output resistors; each
feedback connection senses the actual output node, not the internal
amplifier output. The source graph and normalized jack contacts were
checked against the exact native schematic before simulation.

The unmodified original macro refused on this installed ngspice 44.2
shared library with the diagnostic `MIF-ERROR - unable to find definition
of model a$poly$e.xu1.egnd`. That refusal is retained. A **separate**
diagnostic translates only its two linear POLY statements to algebraic
behavioral sources with the same stated coefficients and direction; the
exact terminal DOS EOF marker and CR transport are removed after hash
verification. No fitted parameters or new device values were added.
The translated result has not been cross-qualified against an engine
running the original macro.

With six independent macro instances, four explicit jack states, two
AC basis sources, 20/1000/20000 Hz, and explicit external source and
unequal load resistances, 144 follower output observations were obtained
at each of ±15 and ±12 V. Relative to the modeled input, the largest
gain deviation is 0.000279 dB and phase deviation 0.346448 degrees.
The ±12 result is an exploratory extrapolation of the manufacturer's
nominal ±15 model, not a vendor characterization. The two LED-feedback
arms, coupling within the shared physical TL074 packages, non-ideal
supply network, mating connector and cable parasitics are not simulated.
No DSP or hardware equivalence is qualified. See the
[exact model identity and diagnostic receipt](../database/source-revision-audits/len-buff-mult-tl074-190.json).

Reproduce the separate local diagnostic with the exact source and model
archive entry; the manufacturer model is not redistributed:

```sh
python scripts/check_len_buff_mult_tl074.py --schematic /path/to/Buff-Mult.kicad_sch \
  --model /path/to/TL074.301 --translate-linear-poly
```

### Feedback-pickup negative control

A separate translated-macro diagnostic held the six 270 Ω output
resistors and all external loads fixed, and moved only the negative
feedback pickup to the amplifier-side of each series resistor. The
original senses the loaded jack-side voltage. Across eight original and
mutated cases, eight frequencies, and six output observations, 384 AC
values were recorded. For the 10 kΩ load the wrong pickup causes
0.231408 dB additional attenuation at 20 Hz, while the full modeled
passband has a nonzero phase deviation even with correct feedback.
The low-frequency error agrees with the corresponding ideal local-sense
resistive divider within 0.002 dB across all six explicit loads and both
rails. This is an independently discriminating topology control, not a
change to the actual source or vendor model. The original vendor POLY
execution, LED branches, complete DSP and physical gates remain unqualified.
[Receipt](../database/source-revision-audits/len-buff-mult-feedback-191.json).

```sh
python scripts/check_len_buff_mult_feedback.py --schematic /path/to/Buff-Mult.kicad_sch \
  --model /path/to/TL074.301
```

### Held-out analog one-pole approximation

Before attempting a discrete DSP implementation, a real reciprocal
one-pole fit of the **translated** macro follower responses used only
20, 1000 and 20000 Hz for training. The disjoint holdout was
125, 500, 2000, 5000, 10000, 15000, 30000 and 40000 Hz, with predeclared
limits 0.001 dB and 0.05 degrees. Twelve separate output/rail fits passed
all 96 held-out complex response observations, worst gain error
0.000599 dB and phase error 0.000048 degrees. Fitted poles range from
approximately 3.3076 to 3.4369 MHz. These are **fitted analog** values for
the specified loads and translated small-signal macro, not asserted
manufacturer component specifications or measured hardware. Direct
digital mapping, roundoff, Nyquist limits, time-domain signals, complete
LED/power behavior and actual vendor POLY execution remain independent
qualification gates. [Fit receipt](../database/source-revision-audits/len-buff-mult-fit-192.json).

```sh
python scripts/check_len_buff_mult_fit.py --schematic /path/to/Buff-Mult.kicad_sch \
  --model /path/to/TL074.301
```

### Actual generated discrete diagnostic (six input-node followers)

The one-pole fits were bilinear-mapped at four internal rates. Eight
Vult programs (four rates and two rail fits) each rendered two separate
8,192-sample basis impulses, in actual generated JS and native C++.
All six outputs were observed, with zero cross-bus output and maximum
JS/native impulse difference below 5.33e-8. The inputs are the loaded
**modeled input-node voltages**, not external jacks or the full device.

At the predeclared .001 dB / .05 degree limits, the translated macro
comparisons were:

| Internal rate | Nominal pass/compared (both) | Mapped pass/compared (both) |
| ---: | ---: | ---: |
| 48 kHz | 60/84 | 72/72 |
| 96 kHz | 72/108 | 84/84 |
| 192 kHz | 96/108 | 96/96 |
| 384 kHz | 108/108 | 96/96 |

Mapped frequencies above the 40 kHz prior analog fit boundary were
explicitly refused. Frequencies at or above internal Nyquist were not
measured. 384 kHz here is a direct internal-rate diagnostic, **not**
proof of an oversampled host, external jack fidelity, original vendor
model execution, or whole-circuit DSP. No failed nominal cases were
promoted. [Measurement summary](../database/source-revision-audits/len-buff-mult-discrete-193.json).

```sh
python scripts/check_len_buff_mult_discrete.py --schematic /path/to/Buff-Mult.kicad_sch \
  --model /path/to/TL074.301
```

### Actual causal base-rate host

The six-output follower callback was then exercised with 48 kHz
input/output and causal interpolation/decimation at 1x, 2x, 4x and 8x.
The same existing Kaiser-windowed FIR taps were applied in JS and in a
compiled C++ ring-buffer host. The native host uses double FIR arithmetic
with a binary32 generated core, not an all-float32 wrapper. Independent
wire controls preserve the measured 64-sample (1.333 ms) delay at factors
above one. JS partitioned blocks and continuous processing produced
identical impulse output; native cross-bus samples were zero.

The absolute comparison removes **only** the declared delay, not the FIR
gain; the separate wire-relative diagnostic divides by the measured
wire response. At .001 dB and .05 degrees versus the translated analog
reference (seven frequencies up to 20 kHz), both implementations passed
60/84, 72/84, 84/84, 84/84 at 1x, 2x, 4x, 8x respectively. 4x is the
first passing factor for this restricted population; no failed 2x cases
are hidden by deembedding. Max JS/native impulse difference was below
7.01e-8. No claim of arbitrary input, plugin, package coupling, LED,
external jack or physical equivalence is made.
[Actual host summary](../database/source-revision-audits/len-buff-mult-host-194.json).

```sh
python scripts/check_len_buff_mult_host.py --schematic /path/to/Buff-Mult.kicad_sch \
  --model /path/to/TL074.301
```

### Fixed jack normalization and external signal inputs

A new approximation includes the drawing's grounded J1 normal, the J5
normal connection to IN-1, both 1 MΩ input bias resistors and declared
1 kΩ external source resistances. Two normalled branches present 500 kΩ
to the source; when J5 is externally driven, each source sees 1 MΩ in this
approximation. These are ideal normal contacts, not claims about measured
active input impedance or physical insertion behavior.

Actual compiled six-output callbacks in the causal 4x host were tested
for all four fixed jack masks, two rails, two independent source impulses
and seven frequencies against the translated TL074 reference. 210 active
comparisons and 462 idle comparisons passed in both JS and native.
Maximum active native error was 0.000260 dB / 0.012917 degrees and idle
error was zero, within the same limits; peak raw JS/native impulse
difference was below 5.60e-8. This is still a restricted six-follower
signal approximation, excluding LED feedback branches and physical
package, power and cable behavior. No original macro or whole-device
qualification. [Actual reference summary](../database/source-revision-audits/len-buff-mult-external-195.json).

### Nonimpulse simultaneous technical signal

The same fixed-mask 4x host was exercised with two independent coherent
small-signal multitones (six frequencies disjoint from the earlier
impulse comparison grid, below 0.15 V). Actual settled output phasors
were compared against the translated macro's independently calculated
small-signal AC response. This is not a full nonlinear transient
reference. All 90 active and 198 idle comparisons passed for both
implementations; peak native active error was 0.000268 dB / 0.011776
degrees, idle error below 8.71e-11 V, and raw JS/native error below
1.57e-8 V. All eight mask/rail runs repeated exactly on native reset,
JS partitioning matched continuous processing, and the silence tail
was below 1e-10 V. This does not qualify the missing LED paths, actual
package or measured hardware.
[Nonimpulse receipt](../database/source-revision-audits/len-buff-mult-nonimpulse-196.json).

### Loading and source-impedance holdout

The same 4x host was frozen. Five independent reference boundary cases
were evaluated without retuning any gain or pole: the nominal loads and
1 kΩ sources, all output loads 1 MΩ, all output loads 1 kΩ, 100 Ω external
sources, and 10 kΩ external sources. Both implementations agreed on the
verdicts: 84/84, 84/84, 48/84, 0/84, and 0/84 respectively (420 total).
The heavy-load phase error reached 0.1263 degrees and the high-source
impedance gain error reached 0.07801 dB. These conditions remain refused
by the fixed approximation under the preregistered .001 dB/.05 degree
limits. The test does not imply that an arbitrary load is supported;
even the passing light-load case is a sampled diagnostic. No source or
device model parameters were altered to rescue these results.
[Holdout receipt](../database/source-revision-audits/len-buff-mult-loading-197.json).

### Whole-source omission ledger

All 32 schematic positions and all 124 explicit numbered contact identities
are now in a [source-bound ledger](../database/source-revision-audits/len-buff-mult-scope-198.json).
The ledger separates contacts of the restricted fitted signal path and
ideal jack/bias assumptions from the power, package, connector and
indicator omissions. It accounts for every contact but does not
certify that all contacts are modeled. The source's manufacturer fields
identify TL074BCN and Kingbright WP937GYW. The original
[Kingbright WP937GYW datasheet](https://www.kingbrightusa.com/images/catalog/spec/wp937gyw.pdf)
shows the two antiparallel junctions: green anode 2/cathode 1 and yellow
anode 1/cathode 2. Its typical forward voltages at 20 mA and 25°C are
2.2 V and 2.1 V, both with 2.5 V maximum. No original LED SPICE model
was verified. The schematic's two LED paths connect between output
pin 14 and feedback pin 13 of the respective amplifier, with a 1 kΩ
resistor from feedback to ground. Under an ideal feedback assumption,
at 0.15 V input the ideal resistor current magnitude is 0.15 mA; the
20 mA datasheet values cannot establish its actual low-current
voltage, color intensity or transient behavior. No LED model was
invented from those numbers. The whole-module DSP gate and physical
gate remain unqualified.
