# Diode drive: native export pilot

In Studio, choose **Convert circuit** and select the original
[antiparallel fixture](../fixtures/factory/antiparallel-drive.cir). Listen
to the same test signal dry or through the modeled drive.
Use **Dry** or **Processed** in the comparison controls to switch at the
same playback position, without changing levels. If playback is paused,
switching keeps it paused. Save the paired
WAVs, native C99 and conversion record. The built-in test uses PCM16 /
32767. For your own audio, choose **Try your own WAV** (mono or stereo PCM16,
48 kHz, up to 30 s). Its PCM16 values map to volts using 32768 as full
scale, and Dry preserves the original file bytes.
Stereo WAV audition processes each channel independently (no linked gain).
The C99 export is unchanged. The browser processes
the recording with the same first-order antialiasing as `drive_next`.
It loads the processing code when the supported circuit opens; once
loaded, the worker can process WAVs offline. No audio is uploaded.

The progress bar and **Cancel WAV processing** leave the last successful
pair available. **Use test signal** restores the demo; neither action
starts playback. Each new file gets fresh drive state. There is no
makeup gain, normalization or resampling. The existing built-in diode
models still use the separate Vult conversion path.

The new profile recognizes one resistor from IN to OUT and two opposite
diodes from OUT to ground sharing one static Shockley model.
It reads literal **IS** and **N** from that model card. Extra loads,
capacitors, junction parasitics, separate models, temperature directives,
and mismatched terminal orientations are outside this native profile.
It does not execute uploaded SPICE decks.

The raw `drive_transfer` solves the static current balance at nominal
27 °C within ±2 V of input. `drive_next` instead uses first-order
antiderivative antialiasing: it averages the transfer over the interval
from the previous input to the current one. This reduces some aliases at
the cost of high-frequency attenuation and a phase shift. It is neither
an alias-free nor a hardware/pedal model. Begin each mono stream with
`DriveState state = {0}`; use `drive_reset` when starting a new stream.
The CPU cost has not been qualified for embedded targets.

For a reproducible local check:

```sh
python -m circuit2vult.drive_factory fixtures/factory/antiparallel-drive.cir drive.c
cc -std=c99 -Wall -Wextra -Werror -c drive.c
python scripts/check_factory_drive.py
python scripts/check_drive_wav_browser.py
```

When linking your host, link `-lm`. The reference checks 801 DC points
against independent ngspice values and repeats the comparison with a
changed series resistor. It checks exact signs, passivity, a topology
rejection case, reduced alias-bin energy for two coherent tones at
44.1/48/96 kHz, and independently integrates the transfer to verify the
audio path. The browser check compares the worker against compiled C99
over 30-second synthetic input, including small input deltas and
opposite-sign transitions across a worker chunk. It also checks offline
rendering, cancellation, retry, and byte-preserving Dry export. These
checks qualify neither arbitrary distortion circuits nor hardware.

## Using a KiCad schematic

Open the [original KiCad file](../fixtures/kicad/diode_drive.kicad_sch).
For your own single-sheet drive, label the ports **IN**, **OUT**, and **GND**.
Use the generic KiCad diode symbol and give both diodes the same model name
as Value. Add identical symbol fields **C2DSP_IS** and **C2DSP_N**, using
literal SPICE numbers. Do not attach a simulator model or external library
for this profile.

Export the schematic locally with KiCad:

```sh
kicad-cli sch export netlist --format kicadxml \
  -o diode_drive.xml diode_drive.kicad_sch
```

Upload the **XML** using **Convert circuit**. Studio reads the explicitly
numbered terminals and parameters and does not invoke KiCad on the server.
The translation record includes the original net names at each pin, the
XML digest and the digest of the downloadable recognized SPICE. A valid XML
with missing or contradictory model evidence reports its connections but
does not replace the current circuit or generate audio. An XML file may
include the original machine's file path; check it before uploading to a
service, or run Studio locally. A PDF or photo does not supply this model
evidence.

To skip the manual XML export step on a trusted local machine with KiCad
installed, convert directly into a **new** output folder:

```sh
python -m circuit2vult.kicad_drive diode_drive.kicad_sch drive-out
```

The command writes the exported XML, recognized SPICE, dry and wet WAVs,
C99, and the conversion record. This one-command path requires local KiCad;
it is not a server-side schematic upload.
