# Two-reservoir leveler

This is an original behavioral effect, not a hardware capture or a
recreation of a commercial optical compressor. The mono input feeds a
full-wave rectifier and two independent RC branches. A weighted sum of the
two reservoir voltages determines the current attenuation. The signed
audio follows its original path multiplied by this gain. There is no
threshold control, makeup gain, stereo link, tube stage, or lookahead.

In Studio, choose **Convert circuit** and upload the
[original leveler netlist](../fixtures/factory/two-reservoir-leveler.cir).
Listen to the supplied dry and processed examples. In both, a louder
conditioning segment is followed by a quieter tone so the gain recovery
is audible.
Use **Dry** or **Processed** in the comparison controls to switch at the
same playback position, without changing levels. If playback is paused,
switching keeps it paused. Download the paired WAVs, generated C99, and conversion
record. Or choose **Try your own WAV** (mono or stereo PCM16, 44.1, 48, or 96 kHz,
up to 30 seconds). The file is processed in the browser without uploading audio.
Stereo WAV audition processes each channel independently (no linked gain).
The WAV keeps its native rate; the existing plugin target still processes at 48 kHz.
Playback starts only when requested. The Dry download preserves the
original WAV bytes, while Processed contains the leveler output. Each
file starts with fresh reservoir state. An unsupported WAV leaves the
previous pair available; **Use test signal** restores the original demos.
The conversion record identifies which WAV pair it describes and keeps
the circuit and generated C99 digests unchanged.
Different resistances and capacitances change the recovery; the native
compiler accepts only bounded literal components and this exact two-branch
topology. Uploaded SPICE is never executed.

```sh
python -m circuit2vult.memory_factory fixtures/factory/two-reservoir-leveler.cir leveler.c
cc -std=c99 -Wall -Wextra -Werror -c leveler.c
python scripts/check_factory_leveler.py
python scripts/check_leveler_wav_browser.py
```

The C host initializes one `Leveler` state per mono stream and calls
`leveler_next`. Link the host with `-lm`. Each reservoir uses the exact
constant-input RC update per sample. The output uses the gain before this
sample's update. Inputs are voltages limited to ±2 V. The reset clears the
reservoirs; no other instance shares state.

The reference test deliberately makes a short, loud burst and a longer,
quieter burst end at the same gain. It applies the same nonzero probe
after each and measures the difference at 100, 200 and 300 ms. This
separates the two-state response from that of a single release law keyed
only to the current gain. It is a topology-level proof against an
independent ngspice reference at 44.1, 48 and 96 kHz. See
[ngspice behavioral sources](https://ngspice.sourceforge.io/docs/ngspice-manual.pdf#page=105)
for the SPICE expression syntax. It does not establish resemblance to a
physical device.

## Local KiCad schematic qualification

The [author-owned KiCad fixture](../fixtures/kicad/two_reservoir_leveler.kicad_sch)
declares the same behavioral model with three explicit sources, two RC
branches, and three schematic contacts for input, output and return. The
input is a named voltage reference in the rectifier and signed output
expressions, not a hidden third pin on either two-terminal source. The
contacts themselves are test points excluded from simulation.

Run this only on trusted local schematics derived from this fixture.
The command was verified on KiCad 10.0.8; it checks the export format, not
the executable version:

```sh
mkdir -p build
python -m circuit2vult.kicad_leveler \
  fixtures/kicad/two_reservoir_leveler.kicad_sch build/kicad-leveler
```

The command exports XML and SPICE from the same local snapshot. It
requires the numbered pin contacts, source polarity, behavioral fields,
values, and named ports to agree across the exports before using the
bounded leveler compiler. It writes the original export bytes, generated
C99, and a JSON record of digests and port bindings. An extra simulation
directive, a changed pin, or an unsupported expression produces no C.
The [example SPICE export](../fixtures/kicad/two_reservoir_leveler-export.cir)
was generated using KiCad 10.0.8. Neither this check nor the Studio
preview runs uploaded SPICE or validates an optical device or general
compressor schematic.

For direct audition in server-backed Studio, export **KiCad XML** with
`kicad-cli sch export netlist --format kicadxml --output leveler.xml SCHEMATIC`
and choose the XML using **Convert circuit**. The supported fixture family
projects its declared contacts and behavioral fields to a bounded model,
then offers the same WAV and C99 as the matching explicit circuit. The
optional local plugin instructions use the downloaded **recognized**
circuit, not the XML. The conversion record binds separate hashes for
the supplied XML and recognized circuit, as well as the native contacts.

Studio does not invoke KiCad or a simulator on upload. The inspection
covers only what the XML declares; schematic directives omitted from
XML are not visible to Studio. Use the local two-export check above to
qualify both exports.
