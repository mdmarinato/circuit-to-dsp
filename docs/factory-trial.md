# Three-circuit factory trial

Use a clean checkout of the candidate you want to test. These are three original circuits, not demonstrations of automatic conversion for arbitrary schematics.

1. **Synth:** Upload [the Schmitt oscillator](../fixtures/factory/schmitt-oscillator.cir). Play the Studio keyboard, hold and release a note, and download playable C99. Open **Build a plugin locally** and download the circuit; build with `--schmitt`. In a CLAP host, send MIDI to the instrument on a track with no audio input. Start at low monitor volume.
2. **Compressor:** Upload [the feed-forward compressor](../fixtures/factory/feedforward-compressor.cir). Choose **Try your own WAV**, using a short PCM16 take at 44.1, 48 or 96 kHz. Compare Dry and Processed; download the two WAVs, C99 and conversion record. Stereo is dual mono, not linked. If the candidate offers a native handoff, download its compressor circuit and use the displayed `--compressor` command on a mono track at its stated rate. Otherwise this is Studio and C99 only: the similarly named leveler plugin does not implement the compressor.
3. **Effect:** Upload [the two-reservoir leveler](../fixtures/factory/two-reservoir-leveler.cir). Listen to the recovery after the loud passage. Download the circuit from **Build a plugin locally** and build with `--leveler`. Try Wet on a 48 kHz mono CLAP or VST3 track. At 44.1/96 kHz this plugin bypasses; that does not limit offline WAV processing in Studio.

Compare hashes from Studio with the local build manifest before loading anything. The [plugin guide](plugins.md) explains the pinned DPF checkout. The test hosts below are Linux checks, not hardware measurements or DAW certification.

## Reproduce the Linux handoff

Install the [browser prerequisites](build.md) and [plugin test prerequisites](plugins.md), including the pinned DPF, Chromium for Playwright, NumPy and Pedalboard. Keep generated evidence outside the source tree or in its ignored `build/`.

```sh
python3 scripts/check_factory_trial.py --dpf build/dpf --out build/factory-trial
```

This opens both Studio routes, tests exact downloads, sends separate MIDI note events to the built CLAP instrument, compares the compressor's local WAV against downloaded C99, and exercises the leveler's CLAP and VST3 output against the same model in Linux hosts. The evidence directory also contains the dry take, its processed WAV, a MIDI-driven CLAP synth WAV and a leveler CLAP WAV made from the same take. Read `trial.json` for the tested source revision, scope and evidence hashes. If the compressor handoff exists, the trial builds and checks that download too. Run with `--require-compressor-plugin` for a candidate that must provide all three native handoffs. That gate uses a local KiCad CLI export of the authored compressor schematic as the input, then builds the recognized circuit downloaded from Studio.

## Candidate packaging gate

- Integrate and review the candidate changes. Record the exact clean commit and tree. Run `make verify`, `make factory-check FACTORY_OUT=build/candidate-qualification FACTORY_BROWSER=chromium` and the three-circuit trial on that tree. Resolve failed or skipped required checks before packaging. Keep browser, software host, simulator and physical-device evidence separate.
- Prepare the next unused candidate version everywhere the version tests check it, including the npm lockfile, versioned browser assets and the new `downloads/vVERSION/README.md`. Do not change the stable links, tag or deployment. Never reuse an existing tag to distribute different bytes.
- On that exact committed version, run `bash scripts/package_release.sh vVERSION build/candidate-package`, then `(cd build/candidate-package && sha256sum -c SHA256SUMS.txt)`. The three payloads are a source tarball, a source ZIP and `poc-00.html`; `SHA256SUMS.txt` is the fourth file. Check those names, the expected version and that each archive contains the trial sources and instructions. Do not ship hosts, DPF, private audio or unreviewed third-party fixtures in that source package.
- Compare tar and ZIP payloads with the reviewed tree; verify the POC bytes against `git show HEAD:web/monotron.html`. Preserve the evidence and package digests separately. This is local preparation, not a release.
- Only after publication is authorized and the integrated candidate passes: the [release workflow](../.github/workflows/release.yml) handles the new tag, verifies checks, builds and marks the candidate as a prerelease without replacing Latest. After that run, re-download all four assets, check their SHA-256, the tag's commit and the unchanged stable Latest.
