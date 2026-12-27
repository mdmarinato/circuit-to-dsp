# CA-72: original oscillator library intake

[Idle Foundry's CA-72](https://github.com/idlefoundry/ca-72/tree/04f58b08d8c4029564e02a8b245419433e22a618)
is an Apache-2.0 software project modelling an old-board Minimoog Model D.
This intake test uses the publisher's
[`board1-vco.lib`](https://github.com/idlefoundry/ca-72/blob/04f58b08d8c4029564e02a8b245419433e22a618/circuits/boards/board1-vco.lib)
without editing or redistributing it. The Git blob is
`b794e676f46033e6ccc53566f5a3146465bf9f58`; the SHA-256 is
`8c36e3e42788fae4059f60a79d5e10fd48cf2b6625c7e5190571bb95383c3183`.
It is a parameterized SPICE **library**, not a self-contained execution deck
or the complete instrument.

With the locked browser dependencies installed, run
`python -m scripts.check_ca72_library_intake /path/to/board1-vco.lib`
against a compatible Chromium configured for the Factory browser. It
checks the exact original payload sent on both mounts. Studio now sends
selected `.lib` files through the text intake path even when their MIME
type is generic. This gives a circuit-specific diagnostic, not support for
executing libraries. The original file returns HTTP 422 at the
`.subckt` on line 37. No DSP request follows that refusal; the previous
circuit remains active and the next owned RC file loads. No upstream library,
device model, simulation controls, plugin or media was executed.

The publisher's separate
[tracking dataset](https://github.com/idlefoundry/ca-72/blob/04f58b08d8c4029564e02a8b245419433e22a618/circuits/boards/reference/vco1-tracking.json)
contains 90 points from ngspice 47. At the published Folkman1973 trims,
R8 keys 12, 24 and 36 yield 174.638, 349.126 and 697.947 Hz respectively.
These are the publisher's simulation values, not a Circuit2DSP replay.
A [separate pulse comparison](https://github.com/idlefoundry/ca-72/blob/04f58b08d8c4029564e02a8b245419433e22a618/docs/calibration/pulse-source-20261022.md)
reports narrow duty changing from 0.179039 to 0.189008 with the real selector
network. A frequency-only check would not validate that behaviour. Do not
combine these references as one configuration. The publisher's startup
switch belongs to its bench, not to the instrument.

The next numerical step requires the exact simulator-ready bench and model
dependencies, verified independently without discarding startup,
temperature or model behaviour. Current result: intake refusal only, not a
Gate 8 positive, a conversion, or hardware validation.

## Static dependency audit

The publisher's
[bench header](https://github.com/idlefoundry/ca-72/blob/04f58b08d8c4029564e02a8b245419433e22a618/crates/ca72-lab/src/bench.rs)
names five libraries. Place their pinned originals in one directory and run
`python -m scripts.check_ca72_vco_dependencies LIBRARY_DIRECTORY`. The audit
pins every file hash, reads declarations only, and checks listed primitive
model bindings and subcircuit arity. It does not evaluate values or SPICE
commands, resolve file paths from the inputs, generate a netlist, or run the
bench. The five libraries are not redistributed.

The VCO definition contains 13 ports and 72 component/instance records,
including 14 BJTs, two JFETs and two powered 741 instances. Three explicit
CA3046 substrate contacts share the declared `sub` node. Thirteen rows are
parameterized and R20 applies the given temperature coefficient. The reference
rails use a third 741 when the separately declared reference block is
instantiated. The 741 declares two polynomial controlled sources and local
diode/BJT models; it is not equivalent to a static ideal three-pin amplifier.
The inventory also sees three other library blocks, not necessarily instantiated
in the VCO 1 bench. No declared instance in the supplied library set lacked
its named model or subcircuit arity. This does not establish dynamic behavior
or validate the generated top-level simulator deck.

## Numerical R8 check: absolute pitch remains unverified

An independently written local bench used the five unchanged pinned libraries,
publisher Folkman1973 trims and three published keyboard voltages. Its startup
switch holds the ramp until about 1 µs, using the publisher's documented
fixture convention. This is not the publisher's generated deck. It omits no
declared library parts and does not run the publisher's code. Only numeric
voltage traces were used, with the first two full crossing intervals skipped.
The gate is ≤1 cent peak absolute frequency error, with a separate input control
for the conventional but incorrect 1 V/octave keyboard scale.

| Key | Publisher, ngspice 47 | Local ngspice 44.2 | Absolute offset |
|---|---:|---:|---:|
| 12 | 174.638 Hz | 181.846 Hz | +70.014 cents |
| 24 | 349.126 Hz | 363.534 Hz | +70.010 cents |
| 36 | 697.947 Hz | 726.752 Hz | +70.015 cents |

The local runs completed. Ramp swing was 3.986–3.991 Vpp and the held two-octave
interval differed by only 0.00018 cents. The wrong keyboard scale changed the
high point by −62.23 cents relative to the same local bench. The timing-current
operating point was already about 4.13% higher than the published reference at
all three keys. An additional 24–27 °C scan at key 12 varied frequency only
from 181.822 to 181.894 Hz; this is not evidence of the offset's cause.
No pitch correction or model fitting was applied. Resolve the operating-point
difference on the same simulator version and, if available, the exact emitted
bench before testing pulse duty or claiming a match. This is an actual
electrical simulation, not Studio DSP, an independent measured instrument,
or a complete synth.

Run `python -m scripts.check_ca72_r8_reference LIBRARY_DIRECTORY SPICE2POLY_MODULE`.
The directory also needs the pinned tracking JSON. The runner checks the
local 44.2 shared library and the exact `spice2poly.cm` module from
[Debian's amd64 ngspice package](https://packages.debian.org/trixie/amd64/ngspice/download).
The module enables the original 741 polynomial sources; the bare shared
library alone refused them. This check can use a privately extracted module
without installing a system package. The expected diagnostic exit for the
recorded inputs is **1** (absolute pitch failed).

## Cause isolated: the tracking fixture predates the external-input resistor change

The same tracking JSON blob (`ba565d3e0e7b7e0e823b5290924ba435b4089b63`)
already existed in the
[original reference revision](https://github.com/idlefoundry/ca-72/tree/c00f165bb1a5b847a032f0a00267aadb0bd6d340).
Its bench used 51.1 kΩ for R38. A subsequent
[external-input calibration change](https://github.com/idlefoundry/ca-72/commit/43458188802d13a604bacb29572e21ec5b5a1e77)
set R38 to 50.5 kΩ but did not replace that JSON. Although the source is at 0 V,
the summing node is not; R38 still affects the converter's operating point.

The same 44.2 simulator tested all four combinations at the original three R8
points, holding all other settings fixed within each revision. Peak absolute
pitch error and peak relative timing-current error versus the recorded 47 data:

| Libraries and bench revision | R38 | Pitch | Timing current |
|---|---:|---:|---:|
| Current | 50.5 kΩ | 70.01456 cents | 4.13545% |
| Current, diagnostic swap | 51.1 kΩ | 0.00091 cents | <0.00000001% |
| Original | 51.1 kΩ | 0.00023 cents | 0% |
| Original, reverse diagnostic swap | 50.5 kΩ | 70.01467 cents | 4.13545% |

The original bench matches the recorded values at these three points without
retuning. The resistor swap explains the offset in both directions; it is not
a recommended change to the current model. The published historical data
must not certify the newer revision. This result is neither a product DSP
conversion nor a physical measurement, and does not qualify Gate 8.

To reproduce, place the five libraries and tracking JSON from each exact
revision in separate folders. Run
`python -m scripts.check_ca72_r8_reference CURRENT_DIR SPICE2POLY_MODULE --historical ORIGINAL_DIR`.
This checks all input hashes before simulation and exits 0 only if both
matched cases meet the existing one-cent bound and both mismatched cases
expose the offset. The original invocation without `--historical` is still
expected to exit 1. No upstream tool or media was run.

## Historical tracking grid and startup resistance

Run `python -m scripts.check_ca72_tracking ORIGINAL_DIR SPICE2POLY_MODULE`
with the same pinned original files and Debian 44.2 module as above. The
[historical bench](https://github.com/idlefoundry/ca-72/blob/c00f165bb1a5b847a032f0a00267aadb0bd6d340/crates/ca72-lab/src/vco.rs)
assigns Lo, R32, R16, R8, R4 and R2 taps 9, 4, 3, 2, 1 and 0 octaves
below R2. Each has 15 keys from 0 through 42 in steps of three. The
13-position VCO connection is sum, pos, sum (trim), ramp, buf, saw,
tri, rect, width, vp, vn, m5, m4. The historical R38 is 51.1 kΩ.

The grid requires every pitch within 1 cent and every held operating
current within 0.1% of the publisher's simulated value. Both thresholds
were fixed before the sweep. The original three-key local reconstruction
used a 1 Ω startup switch. The historical source specifies 1 mΩ.
The grid uses that published value and retains the failure (exit 1).

| Startup resistance | Pitch passes | Peak error (cents) | Current passes | Peak relative error |
|---|---:|---:|---:|---:|
| 1 Ω diagnostic (7858505) | 90/90 | 0.001743 | 89/90 | 0.45057% |
| 1 mΩ published (a3b93af) | 90/90 | 0.006385 | 2/90 | 0.47727% |

At R16 key 18 the published switch resolves the current mismatch but
introduces discrepancies elsewhere. A separate Debian ngspice 47
spot check reproduced the 44.2 relative current errors at R16 key 18,
R8 key 12 and R2 key 42. The cause remains open. Do not choose a
different switch per key. As a negative control, connecting R4 key 21
to the R8 tap in the 1 Ω reconstruction missed by −1199.974 cents.
These are electrical simulations. They establish neither conversion
nor waveform fidelity, physical tracking, or export.

## Held operating point and Q10 reset conduction

Run `python -m scripts.check_ca72_hold ORIGINAL_DIR SPICE2POLY_MODULE`
with the pinned historical inputs and Debian 44.2 binaries above. The
report covers 270 DC solves. Exit 1 is the expected mismatch. The command
requires every original point to satisfy both the clamp and current checks.
Diagnostic cases cannot replace any original point.

The local bench observes the capacitor node, the hold source current,
the Q10 reset transistor collector current and the VEXP timing probe.
It checks the switch drop within 10 nV and the signed sum of the three
currents within 1 nA (peak residual below 13 pA). A held point requires
less than 1 mV deviation from −2 V and less than 1 µA absolute Q10 current.
A rise above 100 mV with Q10 sourcing more than 100 mA identifies the
other observed state. Intermediate states stop the diagnostic. These
thresholds separate the simulated states and are not hardware ratings.

| Fixture | Held | Current within 0.1% | Both |
|---|---:|---:|---:|
| Historical 1 mΩ | 90 | 2 | 2 |
| Diagnostic 1 Ω | 1 | 89 | 1 |
| Diagnostic 1 Ω with reset node hint | 17 | 75 | 2 |

At R8 key 12 the historical clamp gives −2.000000007 V and 6.97436 µA.
The 1 Ω case matches 7.00711 µA but the ramp rises to −1.685377 V and
Q10 sources 314.63 mA into the node. Across the 89 conducting points
Q10 sources 301.95–314.63 mA. This explains why the apparent improvement
in current agreement cannot certify the hold condition.

A uniform `.nodeset v(x1.rst)=-0.9` initial solver hint changes 16 of
the 90 states at fixed 1 Ω. R16 key 18 becomes held and matches current,
while 15 other keys lose current agreement. This hint is restricted to
DC diagnostics. No per-key tuning or change to transient startup was made.
The publisher's tracking JSON lacks the held ramp and Q10 readings.
Obtain those readings and the emitted deck to identify its operating
point. The observed branch sensitivity does not establish which state
the publisher used. No Studio conversion or physical measurement is claimed.
