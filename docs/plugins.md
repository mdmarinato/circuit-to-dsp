# Build a native audio plugin

[Circuit2DSP](../README.md) · [Play music](controls.md#play-music) · [Build and test](build.md)

The baseline build uses Linux x86-64 with Git, GNU Make, g++, Python 3.12 and Node 22. The hosted service never builds native code. Only compile code you trust. A Vult file and its native output can execute code on your computer.

## From Studio to a track

1. Choose a circuit, select **OUT** and set its component values. Run validation where available. Use **Export Vult** to save the model. For a Monotron line effect set **Ribbon gate** to **Off** and **Line input** to 100% on the instrument before exporting. The music panel's performance settings are temporary.
2. In the project root, install dependencies and get the pinned [DPF revision](https://github.com/DISTRHO/DPF/tree/4238e1c7f0351bbe488d79f0899c540543ac7583). The command below builds the NPN example. Replace the source path with your own export to build another effect.

```bash
npm ci
git clone https://github.com/DISTRHO/DPF.git build/dpf
git -C build/dpf checkout --detach 4238e1c7f0351bbe488d79f0899c540543ac7583
python3 scripts/build_plugin.py web/references/differential_drive.vult --dpf build/dpf
```

3. Add the appropriate location to your host's plugin search path or copy the entire `.vst3` directory to `~/.vst3/`, the `.clap` file to `~/.clap/` or the `-ladspa.so` file to `~/.ladspa/`. The default output is `build/plugins/`. Rescan and search for the printed name starting with **C2**.
4. Start a 48 kHz mono track at low volume. Automate **Wet** from 0 to 1. Other sample rates pass through unchanged. The generated processor mixes the original sample with the Vult output, smooths the mix over about 5 ms, silences nonfinite results and limits the result to ±1. A full-scale input sample corresponds to one input unit in the exported code. Voltage probes can clip. Reduce input gain before testing.

## Native two-reservoir leveler preview

Use the original [leveler circuit](factory-leveler.md), or the recognized
`.cir` from a supported KiCad XML import in Studio. Do not use a C file. With the same pinned DPF checkout, run:

```bash
python3 scripts/build_plugin.py fixtures/factory/two-reservoir-leveler.cir \
  --leveler --dpf build/dpf --output build/leveler
```

This local mode parses only the supported two-reservoir topology and
recreates the exact C99 available from Studio. It does not accept
arbitrary C, execute SPICE, or send code to a server. The output includes
the generated C99 and a build manifest with its SHA-256 and the circuit's
SHA-256. The mono, headless plugin exposes **Wet**, **Input gain** and
**Output gain**. Recovery constants are fixed by the source circuit.
Processing is at 48 kHz; other rates are bypassed, not resampled.

The Linux host check compares CLAP and VST3 output sample-for-sample
against separately compiled C99 from Studio, checks fresh and reactivated
CLAP instances and checks the bypass behavior at 44.1 and 96 kHz.
It also checks the VST3 mix and gain controls after the smoothing settles.
Use the same Pedalboard dependency described below:

```bash
python3 scripts/check_leveler_plugin.py --dpf build/dpf --out build/leveler-check
```

Choose a new output directory for this qualification. It is a Linux
test-host result, not a session test in a DAW, optical hardware parity,
or a signed release. The existing DPF lifetime warnings may appear
when the VST3 test host unloads the plugin.

To probe the original leveler's rate boundary without producing media or
diagnostic sample files, use the separately trusted mono VST3 bundle:

```bash
python3 scripts/check_leveler_vst3_rate_controls.py \
  --bundle build/leveler/C2tworeservoirleveler5160d68d.vst3 \
  --module-sha256 "$MODULE_SHA256"
```

Use an independently recorded digest of the built module. This Linux probe
sets Wet, input gain and output gain to non-unity values and uses two
buffer sizes. It tests every float32 bit, including signed zero, at
44.1/96 kHz; active processing at 48 kHz before and after rejects an
always-bypassed instance. It is a Pedalboard check, not an Ardour signal
test or a claim about other rates or profiles.

## Feed-forward compressor

The [bounded feed-forward compressor](factory-compressor.md#local-clap-and-vst3)
also builds locally from its recognized `.cir` using `--compressor`.
It is a separate mono CLAP and VST3 effect with the same 48 kHz processing
and pass-through elsewhere. Its detector is fixed by the source. The
three gain/mix controls start at unity, with no automatic makeup.

## Stereo and editor

For independent stereo processing and a native gain and mix editor, initialize the pinned graphics submodule and build a separate bundle.

```bash
git -C build/dpf submodule update --init --recursive
python3 scripts/build_plugin.py web/references/differential_drive.vult --dpf build/dpf --stereo --editor --output build/stereo
```

The stereo ID differs from mono. Input gain, wet mix and output gain support host automation. Linux editor builds require pkg-config and the X11 and OpenGL development headers. The builder checks for both modules before compiling. Windows builds use MSYS2 Make and MinGW-w64 GCC in PATH with native Python and Node. macOS uses the Xcode command line tools. See the [desktop matrix](../.github/workflows/desktop.yml) for reproducible hosts and current build status. The stereo check compiles VST3 and CLAP, then renders both channels and tests automation with Pedalboard on VST3. [Verification on Linux, Windows and Intel macOS](https://github.com/mdmarinato/circuit2dsp/actions/runs/49710186616) passed for the differential drive. Windows opens the inner VST3 module. Apple Silicon remains unverified. On Linux the [CLAP test host](../plugins/check_editor.cpp) also opens and closes the embedded X11 editor twice and restores automated output gain in a new instance.

## Scope and checks

The [builder](../scripts/build_plugin.py) handles a single real input and output through `process` using the locked Vult compiler and a small float runtime. Each instance owns its history. The source digest supplies the plugin ID. A changed export creates a separate plugin. Keep older builds for existing sessions. The native plugin uses the exported DSP and the host's parameter view. The browser's MIDI keyboard, recording and listening filters stay in Studio.

In an isolated Python environment install `python3 -m pip install numpy==2.3.5 pedalboard==0.9.26`. Run `bash scripts/check_plugins.sh build/dpf` to build the Monotron, CGS26 and differential drive. The [Linux host test](../plugins/check.cpp) loads the VST3 factory symbol and processes a tone in CLAP and LADSPA. LADSPA additionally checks reset and 44.1 kHz bypass. The [VST3 host check](../scripts/check_vst3.py) uses Pedalboard to render one second of a 440 Hz tone, test the wet control and verify 44.1 kHz bypass. DPF can report reference-count warnings when this host unloads the processor. Individual DAWs, signing and notarization remain unverified.

Keep the DPF notice copied to the output directory. Check [licenses](licenses.md) and your source material before redistributing builds. Native binaries and DPF are excluded from the source release.

### Linux host checks

With Qtractor 1.5.4 on Debian 13, the scanner listed the differential drive CLAP and the shared object inside its VST3 bundle. With pkg-config and graphics headers installed, both reported an editor, stereo I/O and three controls. An earlier build without pkg-config silently omitted the editor and logged a DPF controller assertion while scanning VST3. Editor interaction, automation playback and reopening a full Qtractor session still need a DAW test.

[The stereo test](../scripts/check_stereo_plugin.py) runs the VST3 through Pedalboard. It restores a saved state in a second instance and checks all three controls and rendered audio. On Linux, DPF logged processor and controller lifetime warnings on teardown.

## Start from a generated circuit in Studio

For a recognized Schmitt oscillator or two-reservoir leveler, open
**Build a plugin locally** under the generated preview. Download the
offered circuit, put it in the checkout, and run the displayed command
with your pinned DPF checkout. This is the original upload for text
circuits, and the recognized bounded netlist for a KiCad leveler. The
browser verifies those bytes against the conversion record; no native
compiler runs on the server.

Compare the circuit and C99 SHA-256 values in Studio with the generated
`.build.json` before installing anything. The [Schmitt instrument](factory-schmitt-voice.md)
is mono CLAP with a MIDI input and no audio input; the
[leveler](factory-leveler.md) is a mono audio effect for VST3 or CLAP.
These previews were tested in Linux test hosts, not certified across DAWs.
Other generated profiles do not offer this handoff.
