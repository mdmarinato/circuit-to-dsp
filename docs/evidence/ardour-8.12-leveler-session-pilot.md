# Linux Ardour VST3 session pilot: partial evidence

**Observed:** the same mono two-reservoir leveler VST3 was scanned, loaded
into a 48 kHz Ardour session, saved with Wet at 0.25 and reopened in a
separate Ardour process at 0.25 after the transport processed silence
before saving. This is the real Ardour engine via its Lua utility and
Dummy backend, not a generic plugin host or a graphical DAW test.

- Host: Debian 13, Linux x86-64; Ardour Debian package
  `1:8.12.0+ds-1` (amd64), SHA-256
  `7713c7c87b9ba7dd8560471c088a96953f4f4d4bda76cf72b865299a48d20af8`.
  The package was checked against Debian's signed index and extracted
  under a temporary directory, not installed system-wide. Additional
  extracted libraries: `liblo7 0.32-2` and `libvamp-hostsdk3t64 2.10.0-5`.
- Source commit `655cec5b1933c8c4975bfec542074898d01e0cab`, tree
  `7932a1aa9b3714720b2bee1180b52757bc6d6f70`; DPF
  `4238e1c7f0351bbe488d79f0899c540543ac7583`. Build the leveler from the
  [owned fixture](../../fixtures/factory/two-reservoir-leveler.cir) using
  the [documented plugin command](../plugins.md).
  The source netlist SHA-256 was
  `e2e96c7e18fba60b47aafb814c7c2dffefdec0abaabc24977ba7f6a435363b83`.
- Host name for this plugin: `C2tworeservoirleveler5160d68d`; VST3 class
  UID `2046504473616C638DD6606100000000`. The bundle contained one file,
  `Contents/x86_64-linux/C2tworeservoirleveler5160d68d.so`, SHA-256
  `07f7c9e7b73b1f5a10148e1d6d506b93030f38006f174b5cf00498264fcde88c`.
  The module in the scan location was byte-identical to the build.
  This is a file digest, not a qualified archive receipt.

## Procedure and observations

Use a fresh HOME and XDG config/cache/data directories, with the built
bundle under that HOME's `.vst3/`. Run the scanner and both Lua
processes in the same environment. In an extracted Debian tree, point
`LD_LIBRARY_PATH` at the extracted `usr/lib/ardour8` and
`usr/lib/x86_64-linux-gnu`; set `ARDOUR_DLL_PATH` to the Ardour library
directory and `ARDOUR_CONFIG_PATH` to the extracted `etc/ardour8`.
The pilot set `ARDOUR_DATA_PATH` to an empty scratch directory.
The [8.12 scanner](https://github.com/Ardour/ardour/blob/8.12/libs/fst/vst3-scanner.cc)
takes the bundle path, not its inner module:

```sh
python scripts/build_plugin.py fixtures/factory/two-reservoir-leveler.cir \
  --leveler --dpf "$DPF" --output "$BUILD"
"$ARDOUR_DLL_PATH/ardour-vst3-scanner" -f -v "$HOME/.vst3/C2tworeservoirleveler5160d68d.vst3"
"$ARDOUR_DLL_PATH/luasession" -X save.lua
"$ARDOUR_DLL_PATH/luasession" -X reopen.lua
```

These illustrative script names describe the following actions in the
[Ardour 8.12 Lua utility](https://github.com/Ardour/ardour/blob/8.12/luasession/luasession.cc).
When using an extracted package, invoke `luasession` from the Ardour
library directory rather than its Debian wrapper with system paths. Set
`C2D_SESSION_ROOT` to the same scratch session directory and
`C2D_VST_ID` to the expected UID for both scripts.

1. Open a new 48 kHz session; insert that exact VST3 UID on a mono
   track with no media. Find the parameter by its `Wet` label, set it
   to 0.25 via `ARDOUR.LuaAPI.set_processor_param`, and read it back.
2. Call `session:request_roll` with `ARDOUR.TransportRequestSource.TRS_UI`,
   wait for transport advancement, stop, then call `session:save_state("")`
   and `close_session()`. The pilot checked advancement after 0.4 s,
   then waited 0.15 s after requesting stop. The observed advance was
   16,384 frames.
3. In a new process, load the saved session, check 48 kHz, find the
   track and insert, and verify the same VST3 UID and Wet within
   `1e-5` of 0.25.

```text
DUMMY_TRANSPORT_FRAMES 16384
VST3_SAVED 2046504473616C638DD6606100000000 Wet 0.25
VST3_REOPENED 2046504473616C638DD6606100000000 Wet 0.25
```

The negative control saved immediately, without rolling the transport.
The reopened plugin was still the same UID but reported Wet 1.0. The
saved Ardour parameter and control were 0.25 while the embedded VST3
state contained Wet 1.0. The processed control scopes the observed
difference; it does not establish the general cause or a fix. The
utility reported no MIDI audition synth, and the reopen logged a
Lua dispatch warning. No MIDI was tested.

## Wet envelope storage

A second isolated project used the same Ardour, build, UID and 48 kHz
mono track. With no media, connected track input, transport or export,
one Lua process found Wet via its label, inserted two points with
`ARDOUR.LuaAPI.plugin_automation` and `ControlList:editor_add`, and
saved and closed the session. In a separate process, the same UID and
Wet lane evaluated to 0.25 at frame 0, 0.50 at frame 1200, and 0.75
at frame 2400. Only the endpoints were stored; the midpoint is linear
interpolation.

An independent XML check found exactly two events, `b0 0.25` and
`b192 0.75`, in the matching VST3 Wet lane, with linear interpolation.
The snapshot used constant 120 BPM and Ardour's
[1920 ticks per beat](https://github.com/Ardour/ardour/blob/8.12/libs/temporal/temporal/types.h),
so these are frames 0 and 2400 at 48 kHz. Both checks kept automation
state **Off**. This establishes envelope storage and interpolation,
not parameter application during playback or render. The earlier
immediate-save negative control was not changed.

## Wet control during silent transport

A copy of the envelope snapshot was opened in four fresh processes.
Three set the Wet control's automation state to **Play** through
`Processor:to_automatable()` and `AutomationControl:set_automation_state`;
one kept it **Off**. There was no media, connected track input, or
export. At each probe the reported transport frame was unchanged
before and after both reads. The Ardour automation control and the
host-visible VST3 value agreed within `1e-6`.

| Verified transport cursor (frames at 48 kHz) | Play, observed range across 3 runs | Off, observed |
| ---: | ---: | ---: |
| 1024 | 0.515625000–0.520833313 | 1.0 |
| 2048 | 0.729166687–0.734375000 | 1.0 |
| 3072 | 0.750000000 | 1.0 |

An independent log check required both mid-ramp reads to be increasing
and within their respective 1024-frame forward curve windows, then
the settled value to be within `1e-6` of 0.75. The Off run stayed at
1.0 at all observed frames. These are asynchronous host observations,
not exact per-sample values at the cursor. The
[Ardour VST3 getter](https://github.com/Ardour/ardour/blob/8.12/libs/ardour/vst3_plugin.cc)
returns the host's shadow parameter via the controller's value mapping;
it does not inspect plugin DSP state or output. The cloned snapshot
was byte-identical to the original after testing.

**Still open:** this did not render or examine any audio, verify mono
routing with a signal, repeat/reset, demonstrate that automation changes
the rendered audio, exercise an editor,
check 44.1/96 kHz bypass, or test another DAW, OS or format. No native
package or media was published. Gate 9 remains open; next, render an
owned nonmusical reference through the saved/reopened project and compare
it, then qualify automation and the rate boundary separately.

### Repeat the same narrow smoke

Using the trusted preprovisioned 8.12 executables, libraries, and owned
leveler bundle described above:

```sh
python scripts/check_ardour_leveler_session.py \
  --ardlua "$ARDOUR_DLL_PATH/luasession" \
  --scanner "$ARDOUR_DLL_PATH/ardour-vst3-scanner" \
  --bundle "$BUILD/C2tworeservoirleveler5160d68d.vst3" \
  --out "$SCRATCH/new-session-smoke"
```

The output directory must not exist. The wrapper stages the bundle
there, gives each process the same private HOME and XDG directories,
and retains logs, the session and a SHA-256 receipt. This isolates
preferences, not the operating system: use only trusted binaries and a
trusted bundle. A zero exit alone is not success. Saved/reopened
markers follow assertions and session close, and the scanner must
report the expected UID. The wrapper uses an empty mono track and does
not render. A passing receipt qualifies only the partial scope above.

Add `--wet-play-off` to repeat the envelope storage and control-path
probes as well. The optional stage creates a separate empty snapshot
and checks the persisted two-point lane before running three Play cases
and one Off control. Each process gets its own copy of that snapshot.
The stage requires complete observations at the three 1024-frame Dummy
cursor probes, fails if any probe is missed, and does not retry failed
runs. Lua readback must agree within `1e-6`; the independent log parser
checks increasing values within the forward block windows, the settled
endpoint, and the unchanged Off control. This option never renders
audio and does not convert the partial receipt into Gate 9 evidence.

### Bind the actual staged module

For an exact artifact run add `--module-sha256 DIGEST`, using the
independently recorded digest of the bundle's sole Linux `.so`.
A mismatch stops before staging the bundle or starting the scanner.
The smoke always hashes the staged module and checks that the digest,
device and inode stay unchanged around each stage. After the VST3 is
inserted or reopened, the real Ardour process must find an executable
mapping for that same file (exact path, device and inode) in
`/proc/self/maps`. The receipt ties the mapping marker to the staged
digest and records whether a digest was pinned independently.

This is local Linux artifact evidence, not a cryptographic attestation
of the host, isolation against malicious executables, or a substitute
for a trusted source and runtime. It does not qualify the audio output.

### Host enable state at 44.1 and 96 kHz

A separate pilot used the same Debian Ardour 8.12 amd64 Dummy runtime,
the same mono VST3 UID, and the exact module digest above. Each
save/reopen process verified the staged executable mapping. Four
empty projects covered both host states at both rates:

| Actual and nominal rate (Hz), initial and reopened | Saved host enable state | Reopened host state | Snapshot `active` |
| ---: | --- | --- | ---: |
| 44100 | Off | Off | 0 |
| 44100 | On | On | 1 |
| 96000 | Off | Off | 0 |
| 96000 | On | On | 1 |

In the [Ardour 8.12 Lua utility](https://github.com/Ardour/ardour/blob/8.12/luasession/luasession.cc),
create a session with `create_session(dir, "leveler", rate)`, insert the
owned VST3 on a disconnected mono track, and confirm the fresh insert is
enabled. Use `insert:enable(false)` or `insert:enable(true)`, let the
Dummy transport advance on the empty project, then stop, save and close.
Reopen with `load_session(dir, "leveler")` in a separate process. Check
`session:sample_rate()`, `session:nominal_sample_rate()`, the plugin
UID, and `insert:enabled()` without setting state again. An independent
XML check confirmed the expected rate and only the intended VST3
`active` bit, with no media sources or connected track input.

This is **host insert-state persistence**, not proof of the plugin's
internal sample-rate bypass or of signal passthrough on either route.
No media or render was produced; Gate 9's signal-based rate boundary
remains pending.

### In-memory signal-path probe at 44.1, 48 and 96 kHz

The opt-in `--numeric-rate-probe` runs a real Ardour 8.12 mono transport
through the exact same staged VST3 module before saving and after reopening
in a new process. It inserts a numerical source (constant, exactly
representable 0.5) before the VST3 and a meter after it. The meter reads
block minimum and maximum and writes zero to the track output; the Dummy
backend has no physical output. The empty sessions contain no source or
recorded media. The smoke checks actual and nominal rates, all three controls,
transport advancement, exact module mapping, saved route order and active
state. It verifies that reopening did not change the snapshot.

Run the same command above with `--numeric-rate-probe`. The saved values
are Wet 0.5, Input gain 0.75 and Output gain 0.625. The observed last
processed block was:

| Rate and host insert state | Before save | After reopen |
| --- | ---: | ---: |
| 48 kHz, enabled | 0.20593–0.20616 | 0.20095–0.20100 |
| 48 kHz, bypassed by host | 0.5 | 0.5 |
| 44.1 kHz, enabled | 0.5 | 0.5 |
| 96 kHz, enabled | 0.5 | 0.5 |

The 48 kHz enabled case must remain visibly distinct from bypass. The other
cases must preserve 0.5 exactly. These are constant-value probes, not
sample-by-sample parity or proof of unchanged processing for arbitrary
signals. The output of the 48 kHz active probe depends on when the meter
is read, so the two values are not expected to be identical. The receipt
stores the actual last-block bounds and observed cumulative meter frames.

An unprimed control that disabled the insert **before** setting the controls
passed the numerical bypass check but failed control readback after reopen.
The repeatable smoke therefore applies controls while enabled, runs
transport, and then disables the insert before the bypass measurement and
save. This is an Ardour workflow observation, not a fix to the VST3 or a
cross-host claim. No DAW media render, plugin editor, transport automation
effect on signal, another DAW/OS, or hardware was qualified. Gate 9 remains
open.

### Signed-sequence extension

Add `--numeric-pattern` to the numeric probe to replace the DC source with
eight exactly representable signed test values in a deliberately asymmetric
order. The sink compares every sample of the observed block against the
expected value at the same index and then zeros the entire output buffer.
No media file, physical sound device or render is used. This is a
last-block test, not a claim that the meter recorded every transport block.

On Ardour 8.12 Linux x86-64 with the same Linux VST3 module and controls,
all 11 stages passed. Host bypass at 48 kHz and internal bypass at 44.1
and 96 kHz each preserved all 1,024 compared values in both the save
and reopen phases. The 48 kHz enabled case changed 896 of 1,024 samples
in both phases, with nonzero output of both signs. This demonstrates
active processing, not numerical agreement with a reference dynamics
model. Signed zero is not distinguished by this Lua comparison.

In a separate disposable copy, swapping two distinct source positions
without changing its extrema caused exactly 256 mismatches in each
bypassed block. All three bypass save stages failed and their corresponding
reopen stages were not run. The ordinary DC mode was also rerun unchanged
as a regression control. Reopening a checked snapshot still verifies the
exact staged VST3 mapping, sample rate, routing, controls and snapshot
bytes. Gate 9 remains open: no offline render, sample-accurate automation
effect, plugin editor, or other DAW, operating system or hardware coverage.
