# Passive SPICE AC test decks

Server-backed Studio can open a bounded subset of standalone AC test decks
without requiring a manual rewrite. The supported order is an ASCII title,
one zero-bias unit AC source (`DC 0 AC 1`, `0 AC 1`, or `AC 1`),
literal supported R/C/L rows, a literal `.ac dec`, `.ac oct`, or `.ac lin`
sweep, then `.end`.
Blank lines and full-line asterisk comments may separate these records.
A declared AC analysis is required to select this importer; a voltage
source alone must not intercept typed oscillator decks. The passive graph still requires IN, OUT and reference 0. A tested
input must use the same IN and 0 identities in both the source and network.
Values retain the original labels, line numbers and source digest. The test
source and sweep are separately recorded in the graph audit. Sweep counts
are labeled as points per decade, points per octave, or total linear points.
Frequency bounds may use a standalone exponent literal or a SPICE scale
suffix, not embedded notation such as `1k5`.

The single AC source can appear before, between, or after the passive
component records, but must precede the final sweep. Studio keeps its
original source line in the audit. Moving the source does not change the
canonical component network or its Vult output. Extra sources, other
active devices, and unrecognized commands remain outside this profile.

Studio **does not execute** the uploaded source or sweep; neither is copied
to the projected circuit. The upload route builds the passive graph, and
ordinary export operates on that recognized graph. It is not a generic
SPICE loader. Nonzero DC bias, nonunit AC settings, reversed or extra
sources, non-passive parts, arbitrary commands and incomplete sweeps are
refused. Existing precision guards also apply. Arbitrary uploaded code,
models and libraries are not executed or loaded.

## Exact upstream comparison

Tested the original MIT-licensed
[Hopexist/spice-lite examples at b0af1f4](https://github.com/Hopexist/spice-lite/tree/b0af1f455b541b8a8758b28114cdd0a5a59ebe1f/examples).
No source files were edited or copied into this repository.

| Original deck | RC.3 graph | Local graph | Vult export of recognized passive graph |
| --- | --- | --- | --- |
| `rc_lowpass.cir` | 422 | 200 | Pass on both mounts |
| `rl_highpass.cir` | 422 | 200 | Pass on both mounts |
| `rlc_bandpass.cir` | 422 | 200 | Pass on both mounts |
| `sallen_key_lp.cir` | 422 | 422 | Refused; controlled source outside this profile |
| `rc_discharge_uic.cir` | 422 | 422 | Refused; transient/initial-condition deck |

On both mounts, direct conversion of the entire original deck remained
refused. There were 46 HTTP requests across the two revisions. The actual
Vult source returned from each recognized graph was compiled, with
byte-identical Vult across mounts. Numerical impulse responses were compared
at seven 48 kHz frequencies (100 Hz through 6 kHz) to separate complex
transfer equations with bilinear mapping. Worst residual across all three
was below `8e-10 dB` and `5e-9°`; no media file was generated. These
are mapped linear-model checks, not equal analog response at unmapped
frequencies or a physical measurement.

These cases informed the input grammar, all come from one source, and
do not add to the blind holdout count. No independent synthesizer or
compressor is qualified. The Node harness checks the actual Studio state
logic with simulated responses.

## Browser round trip

The **Component sources** disclosure preserves component references, original
pin labels and value spelling, and says which source and sweep were not
executed. That notice remains after the normal Vult status replaces the
transient import message.

Run Studio on loopback and point the opt-in checker at the pinned upstream
`examples` directory. It checks each source digest before uploading.

```sh
python app.py --port 3000
# From a second terminal; CHROMIUM_PATH can select a compatible local binary.
node scripts/check_passive_ac_deck_browser.cjs http://127.0.0.1:3000/ /path/to/examples
```

Checked in real Chromium 143.0.7499.0 at `/` and `/circuit2vult/`:
three uploads per mount downloaded both the evidence JSON and Vult. The
downloaded Vult was byte-identical to the previously compiled HTTP results.
The Sallen-Key and transient examples were refused on both mounts, left
the last circuit active, and did not call conversion. No audio was played
or recorded. This is a browser workflow check for the same five inputs,
not a larger independent corpus or a hardware measurement.

## Tutorial shorthand and oscillator dispatch

The exact fenced deck from the MIT-licensed
[SpiceSharp AC tutorial at fdeaf60](https://github.com/SpiceSharp/SpiceSharp/blob/fdeaf604eae5e4bd80b8c44464e38842c2fdbcdf/articles/tutorials/acanalysis.md)
was refused before this change. It now opens on both mounts without editing
the deck. The evidence shows its original test-source line 3 and sweep
line 7, and both Vult downloads match the HTTP artifacts. Eight compiled
response samples at bilinear-mapped frequencies differed from a separately
written ngspice RC reference by at most `1.14e-8 dB` and `2.73e-8°`;
a +20% resistor control differed by `1.58 dB` and `5.19°`.
This example informed the syntax change; it is not blind holdout credit.
No submitted SPICE commands were executed.

The exact MIT
[spice-ts native-literal benchmark at f5c1191](https://github.com/mfiumara/spice-ts/blob/f5c11910d533d6e33ed145d188100194ea5aef8d/benchmarks/ac-native-literals/rc.cir)
remains refused: its embedded frequency literals and `.print` command
are outside this profile, even though linear sweeps are now recognized. In Chromium, it did not replace the last valid circuit
or request conversion. The two authored oscillator controls (switch-based
Schmitt and ideal two-timer) previously intercepted by the passive test
heuristic now reach their typed compilers on both mounts. The tests
intercept preview generation; this is dispatch and model validation,
not a new external synth pass.

```sh
# After obtaining the exact pinned tutorial Markdown and benchmark:
sed -n '/^AC example$/,/^\.END$/p' acanalysis.md > spicesharp-ac.cir
python -m scripts.check_neospice_rc --profile spicesharp spicesharp-ac.cir
# With both original files under /path/to/cases, naming the benchmark spice-ts-native-ac.cir:
node scripts/check_passive_ac_deck_browser.cjs http://127.0.0.1:3000/ /path/to/cases tutorial
```

## Separate transient initial-state reference

The exact published `rc_discharge_uic.cir` is intentionally still outside
the passive AC importer. An [offline numerical check](../../scripts/check_spicelite_uic.py)
runs the pinned deck in ngspice, preserving the original `.ic` and
`.tran` commands for the literal case. It compares each native time point
against the independent exponential for a 1 kΩ, 1 µF discharge starting
at 5 V. A separate energy check compares initial stored energy to remaining
capacitor energy plus integrated resistor dissipation.

- The literal deck produced 511 points, with 14.68 µV maximum voltage
  error and 0.307 nJ energy residual. The finer run produced 1,011 points
  and reduced the observed voltage error to 3.70 µV.
- Dropping the initial condition leaves all voltages at zero, instead of
  1.8394 V at 1 ms. Doubling capacitance gives 3.0327 V at 1 ms.
- Dropping only `uic` while retaining `.ic` still produces the expected
  discharge in this passive case. Its saved trace starts at t = 0,
  unlike the literal UIC trace, whose first point is at 0.1 µs. The
  example distinguishes stored voltage from zero state, not general
  equivalence between operating-point and UIC initialization.

```sh
python -m scripts.check_spicelite_uic /path/to/rc_discharge_uic.cir
```

This bounded external reference does not import or generalize arbitrary
transient decks, qualify a synth or compressor, generate DSP or audio,
or establish physical behavior.

### Generic Studio intake guard

The generic netlist path previously dropped `.ic` just like an ignored
directive: an otherwise recognizable RC graph could be exported with its
declared initial voltage missing. Explicit `.ic` now stops that projection
with a line number and a recommendation to use a SPICE simulator. This
also protects the standalone intake and editor; a comment mentioning
`.ic` is not a directive. Typed, independently validated import profiles
remain separate. The [attached record boundary regression](flat-spice-initial-record-2026-12-30.md)
adds measured punctuation variants and checks standalone Markdown before
extracting the selected block.

The authored RC control carrying `.ic` is refused by graph, convert,
analyze, netlist and WDF on both mounts. The
[browser regression](../../scripts/check_spice_initial_state_browser.py)
exercises the original third-party transient deck, authored plain and
Markdown inputs, and clean follow-up imports on both HTTP mounts and the
standalone page. A refusal keeps the active circuit and its netlist text
unchanged and issues no conversion request for the refused file.

```sh
python -m scripts.check_spice_initial_state_browser /path/to/rc_discharge_uic.cir
```

The generic flat importer also refuses active `.subckt` and `.ends` rows.
Previously, a file containing only an uninstantiated RC subcircuit could
be accepted and exported as a top-level circuit. Both HTTP mounts now
reject that input during graph inspection, analysis, Vult conversion,
netlist extraction and WDF inspection. The message identifies the
directive and source line. Use a verified flat export when importing the
circuit; the importer does not infer how subcircuit ports are connected.

The generic importer also refuses `.inc`, `.include` and `.lib` rather
than silently dropping a model dependency. For example, a diode model
name can match a built-in idealized model while the external library
actually defines different parameters. The diagnostic shows the directive
and line, without opening the target or printing its path. An explicit
built-in model in a self-contained input is unchanged.


## Linear and octave controls

Owned ngspice decks with a 1 kΩ / 100 nF RC network gave 1/2/3 kHz
for `.ac lin 3 1e3 3e3`, and five points from 1 to 4 kHz for
`.ac oct 2 1e3 4e3`. The magnitude agreed with the RC equation
within 2e-16 at all eight points. In the installed ngspice, the separate
owned probe `.ac lin 3 1k5 3k5` used 1 and 3 kHz as endpoints rather
than 1.5 and 3.5 kHz, illustrating why Studio refuses ambiguous spellings.

The browser checks upload both owned decks at both mounts. The downloaded
graph records the different sweep units and exactly matches each input hash;
the exported Vult is byte-identical because the passive network is unchanged.
This does not add support for running uploaded analyses or for external
compressor and synthesizer inputs.
