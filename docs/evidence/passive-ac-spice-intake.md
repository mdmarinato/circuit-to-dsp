# Passive SPICE AC test decks

Server-backed Studio can open a bounded subset of standalone AC test decks
without requiring a manual rewrite. The supported order is an ASCII title,
one `Vname IN 0 DC 0 AC 1` test source, literal supported R/C/L rows (with
optional full-line asterisk comments), a literal `.ac dec` sweep, then
`.end`. The passive graph still requires IN, OUT and reference 0. A tested
input must use the same IN and 0 identities in both the source and network.
Values retain the original labels, line numbers and source digest. The test
source and sweep are separately recorded in the graph audit.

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
