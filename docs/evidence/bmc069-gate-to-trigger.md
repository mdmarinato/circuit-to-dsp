# BMC069 Gate to Trigger Converter — original source

The author page uses BMC69 and the original four-page PDF identifies BMC069. Both source hashes are pinned. The module has two channels, each splitting an input edge into positive rising and falling trigger outputs; IN2 is normalled to IN1. The author describes about 1 ms and +5 V output. The isolated ideal 100 kΩ / 10 nF high-pass time constant is 1 ms; a settled ideal +5 V step remains above the nominal 12/101 V threshold for approximately 3.73965 ms. That is a conditional threshold-duration calculation, not a measured trigger width. BOM lists TL074 as 8-pin DIP yet calls for a 14-pin DIP socket, preserved as a discrepancy.

Raster graph and convert requests return HTTP 422, while page-2 visual review returns HTTP 200 needs review. No native full pin topology, physical duration, comparator saturation or real circuit equivalence is claimed. See `database/source-revision-audits/bmc069-intake-1109.json`.

## Visible source routes

20 fixed resistors, six capacitors, eight diode/LED directions, 14 numbered quad pins, ten numbered power-header roles and six functional three-contact jack roles are reconciled against the original drawing and BOM. IN2's normally closed switch node routes to IN1 tip; the five other W roles are visibly open in the drawing. These W/T/S labels describe functions, not the native numbered contacts of a fitted PJ-323M. Board ground connections are omitted by the source and real continuity is not qualified. See `database/source-revision-audits/bmc069-visible-roles-1110.json`.

## Normalled and patched input RC boundaries

The two original 10 nF / 100 kΩ input paths were independently evaluated with exact PWL exponential recurrence and ngspice under normalled shared-source and separately imposed patched inputs. All 24/24 comparisons pass (2048 frames, worst 0.378 µV). A 5 V imposed gate held for 480 samples at 48 kHz yields 180, 182 or 205 samples above and below the forced nominal thresholds on both normalled lanes for 0, 1 kΩ and 10 kΩ source resistance. These are sample counts at the RC node, not measured trigger duration or actual comparator response. Physical jack switching, contact resistance and real source loading remain unqualified. See `database/source-revision-audits/bmc069-normal-rc-1111.json`.

## Conditional comparator output and load boundary

Each of the four original outputs uses a switching diode, 2.7 kΩ series resistance, 2.2 kΩ shunt and separate 1 kΩ LED branch. With imposed comparator levels, fixed diode drops and resistive output loads, 144/144 independent ngspice DC cases agree within 1e-8 V/A. Eight conditional cases exceed the nominal +5 V stated by the author, retained explicitly. The forced diode states and drops are not original part I-V curves and the forced voltage source is not a TL074 output model; swing under LED load, transition behavior and physical trigger width remain unqualified. See `database/source-revision-audits/bmc069-output-load-1112.json`.

## Two source rail filters and threshold coupling

Both filtered supply rails feed the shared 100 kΩ / 1 kΩ rise and fall dividers separately. With imposed asymmetric rail loads and threshold receiver resistances, 432/432 ngspice AC observations of the driven rail and divider and isolated opposite rail agree with independent complex transfer expressions within 1e-10 V/V. These forced resistances are diagnostic boundaries, not TL074 input impedance or actual supply current. Ground-plane continuity, component ESR and physical threshold remain unresolved. See `database/source-revision-audits/bmc069-rail-threshold-1113.json`.

## Compiled diagnostic four-edge kernel

A standalone compiled C++ kernel implements the original conditional passive RC paths and ideal fixed threshold signs, with explicit normalled/independent inputs and separate rise/fall states for both lanes. Against an independent SciPy causal filter, all 12/12 stimulus/source cases pass: 24,576 frames, 49,152 voltage values and 98,304 four-output sign decisions, zero decision mismatches and worst voltage error under 5e-14 V. Decisions at an exact tie are marked unknown, not fabricated. This is a compiled diagnostic for the bounded ideal RC/threshold roles only, not an actual TL074 comparator model, Vult/plugin integration, jack contact state or complete physical DSP. See `database/source-revision-audits/bmc069-scoped-edge-kernel-1114.json`.

## Candidate TL074 numbered roles and recommended conditions

The pinned [TI TL07x data sheet SLOS080W](https://www.ti.com/lit/ds/symlink/tl072.pdf), table 4-6, maps the four amplifier sections and supply pins to all 14 source pin roles. TL074CN and TL074IN are candidate 14-pin PDIP orderables, not proof of the actual fitted device. The original 8 Pin DIP BOM annotation remains unresolved. For the relevant candidate package class, a forced ±12 V supply gives a recommended input voltage interval of -8 to +12.1 V; the 24 V span is within the 4.5–40 V recommendation. A conditional four-section 1.4 mA-per-amplifier no-load typical current gives 56 mV across the source 10 Ω resistor, but the cited current condition is ±15 V and does not predict actual rail loading. Open-loop saturation, recovery and shared package behavior remain unqualified. See `database/source-revision-audits/bmc069-tl074-pins-1115.json`.

## Translated TL074 open-loop static candidate

The separately pinned [TI TL074.301 model archive](https://www.ti.com/lit/zip/SLOJ068) is used through the existing linear POLY translation, not redistributed. Under imposed ±12 V and ±15 V rails, signed differential levels around both source thresholds, three output loads and explicit conditional switching/LED fixed-drop current branches, 72/72 raw output signs agree. 36/72 terminal levels match the ideal rail-forced boundary within 10 mV; all 36 positive-state levels refuse it and the +5 V nominal target at that limit. Worst rail-forced difference is 0.7591 V. This is a static candidate and ±12 V extrapolation, not native model-engine qualification, actual diode I-V, package loading or comparator overload recovery. See `database/source-revision-audits/bmc069-tl074-static-output-1116.json`.

## Candidate transient timing refusal

The original 10 nF / 100 kΩ input and both threshold dividers now drive two independent translated TL074 candidate sections on imposed rails, with the same fixed-drop conditional loads. Across eight 2048-frame cases at 192 kHz, the actual candidate terminals above an imposed 2.5 V observation threshold disagree with the ideal signs of the simultaneous candidate RC/reference nodes in all eight cases (106 sample-state mismatches). Falling-output candidate counts exceed the ideal sign counts by 10–14 samples, depending on imposed rail/input/load; no predicted pulse duration is substituted for an actual measurement. This is an isolated candidate-model diagnostic, not native POLY execution or proof of actual TL074 recovery, diode response, shared package or whole-circuit timing. See `database/source-revision-audits/bmc069-tl074-transient-1117.json`.
