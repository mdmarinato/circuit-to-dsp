# BMC106 Resonant Glide: original source boundary

Original [author project](https://www.bartonmusicalcircuits.com/resglide/index.html)
and [2023-11-17 documentation](https://www.bartonmusicalcircuits.com/resglide/documentation.pdf)
are pinned in the [intake receipt](../../database/source-revision-audits/bmc106-intake-979.json)
and [replay](../../scripts/check_bmc106_intake.py).
The six-page original includes both channels of the
source schematic on page 3, BOM on page 4, board on
page 5 and explicitly untested alternatives on page 6.
Graph and conversion refuse the image PDF with HTTP
422.

The two independent low-frequency filter channels
each use three unity buffers and a gain-two
resonance amplifier. The A500K dual track slew pot
sets two distinct series resistances (each with
1 kΩ minimum); both 1 µF capacitors and the
33 kΩ resonance ground leg are visible. Both A100K
resonance controls are drawn; the author suggests
B100K as an alternative, not an installed identity.
Actual dual-gang tracking, TL064 orderable, jack
switch wiring and LED behavior remain unresolved.
The author's observation of oscillation does not
certify the exact marginal stability or physical
saturation dynamics.

### CP980 — visible connectivity inventory

The exact pinned p3 drawing contains 125 logical terminal incidences: 18 resistors,
10 capacitors, six potentiometer tracks, two LEDs, eight amplifier sections, four
visible supply pin roles, five wirepads and 14 drawn power connector positions.
Both first-pole capacitors terminate at their own resonance-amplifier outputs;
both second-pole capacitors terminate at ground. The SLEW wipers and contact 3
are shorted in each gang. The connector rows are recorded in drawing order,
not promoted to physical numbered contacts. The drawing has no jack wiring
diagram; actual switched jack routing, package assignment, fitted LED and
pot tracking remain unknown. See [receipt](../../database/source-revision-audits/bmc106-visible-connectivity-980.json).

### CP981 — finite-gain resonance divider

With the output-buffer voltage imposed, infinite amplifier input impedance,
and a memoryless open-loop gain of 100,000, the 100 kΩ RES track and 33 kΩ
lower resistor produce a divider ratio of (33 + 100f)/133, where f is the
electrical fraction measured from contact 1. The 10 kΩ feedback pair gives
finite closed-loop gain A/(1+A/2). SPICE and independent arithmetic agree
in all 45 combinations of five fractions, three forced voltages and three
loads at five nodes (worst 21.52 pV, limit 10 nV). The 0 and 1 endpoints
alias nodes exactly. The ideal resonance coefficient ranges from 66/133
to 2, not from zero to 2. The fitted LED, amplifier output impedance,
actual taper and full feedback stability are not qualified by this
experiment. [Receipt](../../database/source-revision-audits/bmc106-resonance-dc-981.json).

### CP982 — exact ideal-domain stability refusal

With ideal memoryless followers, the second-pole voltage y obeys
`tau1*tau2*y'' + (tau1 + tau2 - tau1*K)*y' + y = x`, where
`tau_i=(1k+500k*g_i)*1uF` and `K=2*(33+100*f)/133`.
The two electrical gang fractions are varied independently as a conditional
mismatch exploration, not as independent physical controls. Exact rational
coefficient signs classify 94/125 profiles as stable, five as marginal
(all equal gangs at maximum ideal resonance), and 26 as unstable.
Marginal and unstable profiles are refused as stable DSP configurations,
not artificially damped. Grounding the first capacitor in the deliberately
wrong topology would falsely classify the extreme mismatch as stable.
These are ideal linear poles, not observed oscillation or fitted-gang
tolerance. [Receipt](../../database/source-revision-audits/bmc106-ideal-stability-982.json).

### CP983 — finite memoryless AC reference in stable ideal domain

Seven admissible electrical profiles, three imposed output loads and ten
frequencies (0.1–5000 Hz) passed all 210 complex comparisons at five
nodes against independent transfer equations. For follower gain
`b=A/(A+1)` and resonance gain `k=A/(1+A/2)*(33+100f)/133`, the
denominator is `(1+s*tau1)*(1+s*tau2)-s*tau1*k*b*b`; the buffered
output numerator is `b^3`. At A=100,000 the largest complex error was
26.73 pV/V against 1 µV/V. All 31 earlier marginal and unstable ideal
profiles remain refused; the LED, frequency-dependent amplifier,
power and physical output impedance remain outside this conditional
comparison. [Receipt](../../database/source-revision-audits/bmc106-finite-ac-983.json).

### CP984 — independent capacitor-state transient

Six stable conditional profiles, including equal minimum gangs at
0.99 resonance fraction, passed 9,600 samples at 48 kHz on each of five
nodes. The independent state uses the actual voltage across C1 and C2,
and a matrix exponential with piecewise-linear synthetic drive, without
changing the earlier ideal-domain refusals. Maximum measured difference
was 5.179 µV at the near-marginal profile (20 µV preset limit).
This is an offline finite memoryless amplifier comparison, not a
physical TL064 slew, overload, LED, or whole-circuit certification.
[Receipt](../../database/source-revision-audits/bmc106-pulse-transient-984.json).

### CP985 — TL064 candidate pin correspondence

TI's [SLOS078N datasheet](https://www.ti.com/lit/ds/symlink/tl064.pdf),
revision August 2023, table 5-1, supplies the fourteen-pin D/J/N/NS/PW/W
role column. The exact downloaded SHA-256 is pinned; the source PDF is
not redistributed. All 28 drawn amplifier and supply roles across the
two diagram channels correspond to that column. The FK package column
is not used. The module BOM permits another pin-compatible quad,
so manufacturer, grade, actual package assignment and electrical
behavior remain unresolved. A pin-compatible role match does not
authorize substituting a TL074 model or claiming a physical TL064
transfer. [Receipt](../../database/source-revision-audits/bmc106-tl064-pin-roles-985.json).

### CP986 — compiled fixed conditional state

Actual Vult-generated JS and native C++ process the six stable profiles
with the synthetic CP984 voltage halved to the bounded host input
domain. Each host passes 230,400 scalar observations over four probes
at 48 kHz, with worst JS error 0.620 nV and worst native error 7.306 µV
against a 20 µV limit. JS replay is identical under partition and reset,
native replay is identical, the out-of-domain native input is refused,
and ideal marginal and unstable controls cannot generate a fixed profile.
This is a fixed offline conditional two-capacitor state, not a plugin
callback or a model of the actual LED/TL064/power and jack wiring.
[Receipt](../../database/source-revision-audits/bmc106-fixed-vult-986.json).

### CP987 — supply filters under imposed conditions

Each drawn rail contains 10 Ω, a 10 µF bulk capacitor and two
0.01 µF bypass capacitors. Independent AC transfer of this exact
visible RC population agrees with 108 SPICE cases (both ±12/±15 V
imposed supply options, separate excited rails, three forced loads,
nine frequencies). Maximum complex error 2.49e-16 V/V; the other rail
remains zero in this isolated ideal circuit. The real IC supply current,
ESR, power distribution, common ground coupling, and numbered connector
pinout are not verified. [Receipt](../../database/source-revision-audits/bmc106-rail-rc-987.json).
