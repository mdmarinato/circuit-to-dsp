# Native instrument intake: RC.3 versus local candidate

The published `v0.10.0-rc.3` tree and this local change were compared on
the same XML bytes through both HTTP mounts. We kept native intake,
declared contacts, DSP export and numerical reference tests separate.

| Original circuit or control | Export | Sheets / components / nets / contacts | RC.3 intake | Local intake |
| --- | --- | --- | --- | --- |
| [Eddy Bergman VCO Maximus](https://github.com/eddybergman-rgb/VCO-MAXIMUS/tree/5c6b168b16b86b67bf1f9d189a9a20048e8ccf2e) | Fresh KiCad 10.0.8 from pinned files | 4 / 114 / 89 / 366 | Refused | Inspection, 21 cross-sheet nets |
| [BleepSound CD40106 VCO](https://github.com/BleepSound/cd40106_vco/tree/6f40484e0270650dfd7ca1640d91a308abf33657) | Fresh KiCad 10.0.8, same bytes as the PDF review comparison | 4 / 127 / 93 / 375 | Refused | Inspection, 9 cross-sheet nets |
| [Bent Wavefield Atari Punk Console](https://github.com/wenbakefield/bent-wavefield/tree/d500381fbee2cdaac9698c79c65a488d2021faf1/apc_synth) | Original published XML | 1 / 8 / 9 / 28 | Inspection | Inspection, physical timer model required |
| Same Atari Punk Console revision | Fresh KiCad 10.0.8 export of the unchanged schematic | 1 / 13 / 14 / 41 | Inspection | Inspection, physical timer model required |
| KiCad repeated-sheet control | Fresh KiCad 10.0.8 | 3 / 68 / 52 / 164 | Refused | Inspection, 4 cross-sheet nets |

The four Maximus schematics were exported from `VCO_Maximus/VCO_Maximus.kicad_sch`
at the pinned revision. The two Atari Punk Console exports were tested
separately, not combined or treated as independent synth designs. Neither
was made to fit the ideal two-timer profile: the required real LM555 model
is still missing. No source file was altered or added to the repository.

Each of these five XML inputs was sent to both `/circuit-graph` and
`/convert` on the root and `/circuit2vult` mounts on each revision:
40 requests total. No request contained an export payload in its
response, and all 20 direct conversions returned 422. The returned
counts were compared with the independently enumerated XML rows. This
cross-check is not a second CAD engine or a validation of wiring on a board.

The installer-free Node harness runs Studio's actual import state code
with a simulated HTTP response on both mounts. It checks that a matching
hierarchy reports inspection and never loads a model, and that replies
with a mismatched digest or an unexpected netlist are refused. The Python
tests cover malformed contacts, ambiguous hierarchy, and refusals for
model-selection headers. No interactive browser was exercised for this
change.

The [owned compressor control](../factory-compressor.md) was also checked
numerically, with separately compiled C and ngspice at 44.1, 48 and 96 kHz.
The worst output error was **4.68 µV**; the worst burst gain error was
**0.00000312 dB**. Doubling release produced 160 ms rather than 80 ms. No
media was written. This is not a Dyna Comp or an optical compressor model.

**Qualification:** improved real native intake, not an independently
qualified external synth/compressor conversion. Keep [Gate 8](../factory-mvp.md)
open. For a first external positive, require the exact component model,
input/output and load, plus an independent startup/frequency or
gain/attack/release reference. Do not claim success for either the famous
name or the graph alone.

## Atari Punk Console: supply contacts and an isolated timing bound

The newer schematic contains an LM324 output buffer that is absent from
the published XML. Its KiCad library defines power pins 4 (V+) and 11
(V−); the fresh XML has signal contacts for the buffer but no net rows
for either supply pin. Studio now reports those exact missing contacts
alongside the independent LM555-model refusal. This describes the export,
not the condition of a physical board. The original XML does not show
the same blocker, and neither file exports DSP. Both mounts agreed. A
wired-supply control, a one-contact control, an unknown symbol and a
component without a signal contact exercise the diagnostic boundary.

For the one-shot only, both exports join U2.6 and U2.7 to the 0.1 µF
capacitor C2 and a variable charging resistor VR1 (470 kΩ in the
published XML, 500 kΩ in the fresh XML). The [TI LM555 datasheet,
SNAS548D §7.4.1](https://www.ti.com/lit/ds/symlink/lm555.pdf) describes
its nominal two-thirds threshold and trigger release condition. With a
capacitor starting at 0 V, an ideal 9 V rail, an open discharge switch
and no load, the first 6 V crossing is `R × C × ln(3)`. An independently
simulated passive ngspice circuit (DC source, one series resistor and that
capacitor to ground, initial voltage 0) gave:

| Isolated RC case | Analytical crossing | ngspice crossing |
| --- | ---: | ---: |
| Published VR1 at 470 kΩ | 51.63478 ms | 51.63478 ms |
| Fresh VR1 at 500 kΩ | 54.93061 ms | 54.93061 ms |
| Half the fresh resistance, sensitivity control | 27.46531 ms | 27.46531 ms |

Transient: `.tran 4u 80m 0 4u uic`, repeated with an 8 µs maximum step;
sample the upward crossing at 6 V by interpolation. Worst error versus
the formula was below 0.05 ns in both numerical runs. No source file
was modified or run in SPICE. This is a passive RC cross-check, **not**
a pulse-width measurement from U2, because the input trigger comes
directly from U1, and real comparator, latch, discharge and rearming
behavior can change the result. U1's input also depends on the unspecified
CV drive. Do not infer pitch, skipped triggers, or the buffer transfer.
Require a verified circuit revision and source/load, a trusted LM555
transient model or measured U1.3/U2.2/U2.3 waveforms, and an LM324 power
unit before any whole-device equivalence test.

### Held-low trigger: a control against the ideal timer shortcut

Run `python -m scripts.check_timer_trigger_window` to recheck the
isolated fresh 500 kΩ / 0.1 µF case. It compares two *ideal* end predicates
in ngspice and checks them against analytical times. One ends an
already-triggered pulse at the RC threshold, the other waits until
both the threshold is crossed and the input trigger has gone high.
The second is motivated by the [TI NE555 functional description](https://www.ti.com/lit/ds/symlink/ne555.pdf);
it is not a vendor LM555 model. The 10 µs release margin is recorded
separately from the ideal predicates, using the
[LM555 application condition](https://www.ti.com/lit/ds/symlink/lm555.pdf).
Neither model predicts the behavior inside the real device's marginal
timing region.

| Time held low in the test | RC-only end | End waiting for trigger release | Meets 10 µs early-release condition |
| --- | ---: | ---: | --- |
| 1 ms | 54.931 ms | 54.931 ms | Yes |
| Release 20 µs before threshold | 54.931 ms | 54.931 ms | Yes |
| Release 5 µs before threshold | 54.931 ms | 54.931 ms | No |
| 80 ms | 54.931 ms | 80.000 ms | No |

The 4 µs and 2 µs maximum-step runs agree within their observation
resolution. The long case distinguishes the predicates by about
25.07 ms even though the short controls cannot. The timer's capacitor
discharge, repeated triggers, and the connected U1 oscillator are not
simulated. This test does not establish that U1 holds the real circuit
low for 80 ms; it establishes why testing only short pulses cannot
clear the blocker. No change to export or supported circuit families.
