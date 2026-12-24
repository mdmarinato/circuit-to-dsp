# Factory plugin acceptance: test host versus DAW session

A plugin build, a scanner result, and a completed DAW session are different
claims. Record the tested commit, bundle, format, host, OS and CPU
architecture. Never promote a whole platform or profile from a different
combination. These are software checks, not circuit or hardware parity.

## Existing evidence and open gates

| Environment | Repository coverage | Still open before a DAW claim |
| --- | --- | --- |
| Linux x86-64 | [Main and release check](../.github/workflows/check.yml) invokes the [native host smoke script](../scripts/check_plugins.sh). Pinned Linux test hosts also exercise specific compressor, leveler, Schmitt, BMC011 and Sallen–Key journeys. | DAW scan, session load/save/reopen, audio or MIDI routing, and profile-specific acceptance for each advertised format. |
| Linux stereo/editor | [Desktop matrix](../.github/workflows/desktop.yml) builds the differential drive's stereo CLAP and VST3 with editor, checks VST3 with Pedalboard, and opens the CLAP editor on X11 in a test host. [Qtractor history](plugins.md#linux-host-checks) reports scanning this build, not a completed session. | Real editor use and session reopen with automation playback. |
| Windows 2022 x86-64 and Intel macOS 26 | Desktop workflow builds the same stereo differential-drive CLAP and VST3 and renders/tests VST3 with Pedalboard. A workflow definition is not a passing run, and a VST3 render is not a CLAP render. | Target DAW session evidence for the exact bundle and profile. No inference about Apple Silicon, signatures, notarization, or other systems. |
| Source release archive | [Release workflow](../.github/workflows/release.yml) calls the main checks and publishes source/reference packaging. It does not qualify or ship a native plugin distribution. | Native bundle artifact identity plus platform install, signing, permissions and session evidence, if needed. |

Prior results do not certify a future candidate. Scope down to the
combination that actually passed. The minimum DAW gate for an advertised
combination is one isolated session whose saved/reopened state can
reproduce the render. If no DAW can be run, mark this gate pending.

## Local test procedure

1. Start from a clean, recorded source commit and tree. Build the trusted
   model and preserve its source/export hash, pinned DPF revision, build
   manifest when provided, full VST3 or CLAP bundle, and license notices.
   ZIP a complete local build for evidence rather than hashing one module
   inside a VST3 bundle. Record OS, architecture and DAW version. Do not
   mix bundle formats or plugin IDs in the same result.
2. In an isolated DAW project, scan the plugin and check its declared
   I/O, controls and editor if supported. Record warnings and failures.
   Start with monitor gain down; do not route modeled voltages as hardware
   CV. Use owned, nonmusical test fixtures: silence, low-level impulses,
   held steps or stereo channel markers. For an instrument use short
   test Note On/Off events and explicit silence, not a musical sequence.
   No commercial recordings or hardware captures are needed.
3. At the documented processing rate compare a render against an
   independent or already qualified numerical reference. Record channels,
   rate, start/stop frames, peak and error bounds. Avoid hidden normalization
   and apply only documented latency compensation. Verify fresh-instance and
   repeat-reset behavior. For controlled effects automate reproducibly and
   allow the documented smoothing before judging settled values.
4. Save, close and re-open the project. Verify channel mapping, settings,
   MIDI/automation where applicable, and repeat the render. Test the
   documented rate boundary: fixed-rate effects that declare bypass must
   pass through; instruments follow their own rate/silence policy.
5. Archive the session log, render metrics and package beside one receipt
   for this test, and review the artifacts manually. Do not attach a session
   containing private media or ship installed binaries as a side effect.

## Validate receipt completeness and hashes

Keep every path relative to the receipt directory. For every case include
a relevant text report, DAW log or captured metrics file. This intentionally
incomplete schema illustration uses placeholders and does **not** claim a pass.

```json
{
  "version": 1,
  "kind": "daw_session",
  "git_head": "<40 lowercase hex characters>",
  "git_tree": "<40 lowercase hex characters>",
  "profile": "controlled_effect",
  "format": "vst3",
  "host": {"name": "<DAW name>", "version": "<version>", "os": "<OS version>", "architecture": "<CPU>"},
  "package": {"path": "local-build.zip", "sha256": "<64 lowercase hex characters>"},
  "cases": {
    "scan": {"result": "passed", "evidence": [{"path": "scan.txt", "sha256": "<64 lowercase hex characters>"}]}
  }
}
```

Every profile requires **scan**, **render_reference**, **repeat_reset**,
**save_reopen** and **rate_boundary**. Add:

| Profile | Additional case keys |
| --- | --- |
| fixed_effect | mono_routing, bypass |
| controlled_effect | mono_routing, bypass, automation |
| stereo_editor_effect | stereo_routing, bypass, automation, editor |
| midi_instrument | midi_routing, note_lifecycle |

```sh
python scripts/check_daw_session_evidence.py /path/to/receipt.json
```

The checker only validates structure and SHA-256 of local files. It
cannot identify the host binary, authenticate the source, verify the
archive contents, inspect a DAW project or attest that the tests ran.
It does not launch the host, install, tag or publish. Use the independent
numerical qualification scripts and inspect the recorded DAW evidence
separately. Never present a synthetic receipt or a headless harness's
report as DAW evidence.

## Local DAW attempt

The [Linux environment diagnostic](evidence/linux-daw-environment-2026-12-23.json)
checks the Debian Qtractor binary and the isolated audio/display stack. The
executor refused the JACK and X server sockets. No plugin was loaded in a DAW,
no session was saved, no render was captured and no session was reopened.
This diagnostic is not a DAW acceptance record and cannot promote a tuple.
Use a workstation with a supported JACK or PipeWire-JACK session and a display,
then record an actual session according to the matrix above.

A later [Ardour 8.12 Linux VST3 pilot](evidence/ardour-8.12-leveler-session-pilot.md)
verified the mono leveler's saved Wet value after silent Dummy transport
processing and reopen in a separate process. The immediate-save control
did not preserve it. This is partial session evidence, not a render or
a completed DAW gate.

## Optional second-OS persistence pilot: Renoise VST3

This is an unexecuted native-project test, not a second-OS result. The
[Renoise downloads](https://www.renoise.com/download/) list Windows and
macOS desktop builds; the demo does not render WAV. This pilot needs a
local DAW installation, an isolated project, and an architecture-matched
VST3 in the [host's standard scan directory](https://tutorials.renoise.com/preferences/).
It does not require rendering or a purchase. No supported unattended/headless
path or upstream CI proof for this test was verified.

For a small XRNX Lua tool in the actual DAW, use
[Application](https://renoise.github.io/xrnx/API/renoise/renoise.Application.html)
`save_song_as` and `load_song` for a native `.xrns`, not an exported preset.
Use the [new-document notifier](https://renoise.github.io/xrnx/API/renoise/renoise.ScriptingTool.html)
and bound the wait for the loaded document's
[track devices and parameters](https://renoise.github.io/docs/Renoise.Song.API.lua.html).
A practical sequence:

1. In an isolated project, confirm the VST3 device path and expected
   parameter identities. Set legal, nondefault values and a deliberate
   active/bypass state. Write a text record of them, save to a new `.xrns`,
   then quit the entire DAW process.
2. In a fresh process, open that `.xrns`, wait for the correct document,
   and read back the same device path, parameter identities/values, and
   active state before changing anything. Log comparison only. A missing
   device or placeholder, wrong document/track/slot, default or changed
   control, or timeout must not pass.
3. Run on the named second OS with its own build hash, architecture and host
   version. Compare declared parameter values, not opaque preset bytes
   across OS builds. Treat passing as `save_reopen` evidence only. It does
   not prove CLAP, the DSP/render cases, or the rest of the acceptance matrix.
