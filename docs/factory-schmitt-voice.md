# Playable Schmitt C99

Upload the [Schmitt fixture](../fixtures/factory/schmitt-oscillator.cir) in
Studio. **Download playable C99** exports a monophonic DSP voice, separate
from **Download fixed-pitch C99** and the preview WAV. The new export uses
the same 256 binary32 Fourier coefficient pairs as the browser keyboard.
Its conversion record lists both the Fourier digest and the playable-C
digest. The export transposes the loaded steady-state Schmitt cycle; it
does not retune the original timing circuit or generate a plugin.

The engine supports MIDI note numbers 48–96 at sample rates from 44,100
to 96,000 Hz. A host supplies note events and plays the returned mono
samples. It computes the cutoff and taper per note, starting at 40% of the
sample rate and reaching zero by 45%. To keep the sample path constant-time,
it fills an 8,192-point float lookup table off the audio thread, then
interpolates between adjacent points. The browser uses its own Web Audio
oscillator; their steady-state pitch and timbre are comparable, but their
phase, envelopes and exact samples are not a compatibility contract.

Minimal host integration (include the generated source in one translation
unit; link with `-lm`):

```c
#include "schmitt-instrument.c"

static SchmittNote a4;
static SchmittKeys voice;

int prepare(double rate) {  /* not on the audio thread */
    return schmitt_keys_init(&voice, rate) &&
           schmitt_keys_prepare(&a4, 69, rate);
}

void audio_note_on(void) { schmitt_keys_on(&voice, &a4); }
void audio_note_off(void) { schmitt_keys_off(&voice); }
double audio_sample(void) { return schmitt_keys_next(&voice); }
```

A first note ramps in over about 8 ms; Note Off ramps to silence over about
18 ms. A pitch change uses a 3 ms crossfade. If another pitch arrives
during that crossfade, `schmitt_keys_on` returns 0 and the host should
keep the latest requested note and retry. Apply note ownership (e.g. last
held key) and discard stale commands in the host; Note Off closes the
current gate. Do not rewrite or destroy a note table in use. Publish
prepared tables with the host's normal synchronization, and check
`schmitt_keys_in_use` from the audio thread before reclaiming an old
table. The C99 source does not provide cross-thread synchronization.

The browser regression downloads and compiles the actual export, checks
its exact Fourier data against the browser payload and measures steady
tones at three pitches and three sample rates. It also checks the release,
pitch changes, and block partitioning. These tests are not a hardware or
DAW certification.

## Local CLAP instrument preview

With a DPF checkout at the revision pinned by `scripts/build_plugin.py`:

```sh
python scripts/build_plugin.py --schmitt --dpf /path/to/DPF \
  --output build/schmitt-clap fixtures/factory/schmitt-oscillator.cir
python scripts/check_schmitt_plugin.py --dpf /path/to/DPF --out build/schmitt-evidence
```

The builder accepts a recognized Schmitt circuit, not arbitrary C or SPICE
models. It uses the same Fourier payload and generated C99 voice as Studio.
The manifest records both hashes and the source circuit hash. This builds a
headless mono CLAP **instrument**; route MIDI to it, not audio. Play MIDI notes
48–96 at 44.1–96 kHz. Outside that rate range the instrument writes silence.

A positive Note On opens the gate regardless of velocity. The latest
accepted note owns it by channel and pitch; other releases do not alter it.
During a pitch crossfade only the latest blocked request is kept, and
its matching Note Off cancels it. No older held key is restored. Note On
with zero velocity is Note Off. Channel CC120 cuts the channel's current
voice, CC123 releases it, and either cancels that channel's queued note.
Note tables are prepared at activation and cached per instance and sample
rate, not compiled or allocated in the audio callback.

The qualification uses a Linux CLAP test host, not a commercial DAW. It
does not certify active CLAP reset, VST3 instrument support, hardware parity,
or Windows/macOS compatibility. The pitch is a transposition of the
modeled steady cycle, not a physical retuning of the circuit.

## CircuitJS catalog oscillator import

Open a CircuitJS compressed export (.ctz), or save the exported drawing text
with a .circuitjs extension. This importer recognizes the catalog’s
single-supply relaxation topology by its actual pin connections, including
the strapped potentiometer and the second amplifier as a unity buffer.
It accepts supported timing-resistance and capacitance changes, but
rejects separate loads, different rails, unsupported flags, or feedback
changes instead of silently substituting a catalog sound.

The stereo preview is centered and scaled: left is Audio Out, and right
is the buffered Audio 2. The 48 kHz C99 and Vult exports model both outputs
in volts under ideal steady-state rails; they do not replay the saved
initial state, model a dated op-amp or certify a physical circuit. The
saved CircuitJS trace qualifies only the original timing values, not
edited variants. The JSON record identifies source bytes, decoded drawing,
pin evidence and all downloadable artifacts by hash.

The keyboard and playable C99 use the buffered Audio 2 cycle alone. They
transpose an analytic, band-limited spectrum rather than retuning the
analog circuit. The stereo fixed-pitch WAV and electrical C99/Vult exports
remain separate and retain both original outputs.


The CircuitJS import also offers **Build a plugin locally**. The original
.ctz or .circuitjs file can be passed to the same build_plugin.py
Schmitt mode. It builds a mono MIDI CLAP instrument from the buffered
Audio 2 voice only and records both the original and decoded source hashes.
It does not install binaries or change the stereo reference outputs.
