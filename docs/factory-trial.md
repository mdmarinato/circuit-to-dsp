# Three-circuit factory trial

Use a clean checkout of the candidate you want to test. These are three original circuits, not demonstrations of automatic conversion for arbitrary schematics.

1. **Synth:** Upload [the Schmitt oscillator](../fixtures/factory/schmitt-oscillator.cir). Play the Studio keyboard, hold and release a note, and download playable C99. Open **Build a plugin locally** and download the circuit; build with `--schmitt`. In a CLAP host, send MIDI to the instrument on a track with no audio input. Start at low monitor volume.
2. **Compressor:** Export the [authored KiCad compressor schematic](../fixtures/kicad/feedforward_compressor.kicad_sch) to XML and upload the XML. The [equivalent text circuit](../fixtures/factory/feedforward-compressor.cir) is also supported. Choose **Try your own WAV**, using a short PCM16 take at 44.1, 48 or 96 kHz. Compare Dry and Processed; download the two WAVs, C99 and conversion record. Stereo is dual mono, not linked. Download the recognized compressor circuit from **Build a plugin locally** and use the displayed `--compressor` command. Try Wet on a mono 48 kHz CLAP or VST3 track; 44.1/96 kHz bypass. The similarly named leveler plugin does not implement this compressor.
3. **Effect:** Upload [the two-reservoir leveler](../fixtures/factory/two-reservoir-leveler.cir). Listen to the recovery after the loud passage. Download the circuit from **Build a plugin locally** and build with `--leveler`. Try Wet on a 48 kHz mono CLAP or VST3 track. At 44.1/96 kHz this plugin bypasses; that does not limit offline WAV processing in Studio.

Compare hashes from Studio with the local build manifest before loading anything. The [plugin guide](plugins.md) explains the pinned DPF checkout. The test hosts below are Linux checks, not hardware measurements or DAW certification.

## Reproduce the Linux handoff

Install the [browser prerequisites](build.md) and [plugin test prerequisites](plugins.md), including the pinned DPF, Chromium for Playwright, NumPy, Pedalboard and KiCad 10 CLI. Keep generated evidence outside the source tree or in its ignored `build/`.

```sh
python3 scripts/check_factory_trial.py --require-compressor-plugin --dpf build/dpf --out build/factory-trial
```

This opens both Studio routes, tests exact downloads, sends separate MIDI note events to the built CLAP instrument, compares the compressor's local WAV against downloaded C99, and exercises the leveler's CLAP and VST3 output against the same model in Linux hosts. The evidence directory also contains the dry take, its processed WAV, a MIDI-driven CLAP synth WAV and a leveler CLAP WAV made from the same take. Read `trial.json` for the tested source revision, scope and evidence hashes. The compressor starts from a local KiCad CLI XML export; the trial builds the recognized circuit downloaded from Studio and verifies that its canonical model hash differs from the uploaded XML hash. Without `--require-compressor-plugin`, the trial can also audit older trees that have the text compressor but no native handoff.

### Numeric-only evidence

Use a fresh output directory when audition files are not needed:

```sh
python3 scripts/check_factory_trial.py --numeric-only --require-compressor-plugin --dpf build/dpf --out build/factory-numeric-trial
```

This mode keeps the Studio handoff, Schmitt MIDI event and pitch probes,
compressor C99 comparison and native host checks, and leveler CLAP/VST3
comparisons. It skips the Schmitt MIDI audition WAV and the separate leveler
audition WAV; their demo hashes are not reported. The compressor still
keeps the fixed-pitch, stepped-level diagnostic input and processed PCM16
files. These are numerical test signals, not recordings or music. The
mode does not skip host dependencies or establish DAW or hardware
qualification.

## Candidate packaging gate

- Integrate and review the candidate changes. Record the exact clean commit and tree. Run `make verify`, `make factory-check FACTORY_OUT=build/candidate-qualification FACTORY_BROWSER=chromium` and the three-circuit trial on that tree. Resolve failed or skipped required checks before packaging. Keep browser, software host, simulator and physical-device evidence separate.
- Prepare the next unused candidate version everywhere the version tests check it, including the npm lockfile, versioned browser assets and the new `downloads/vVERSION/README.md`. Do not change the stable links, tag or deployment. Never reuse an existing tag to distribute different bytes.
- On that exact committed version, run `bash scripts/package_release.sh vVERSION build/candidate-package`, then `(cd build/candidate-package && sha256sum -c SHA256SUMS.txt)`. The three payloads are a source tarball, a source ZIP and `poc-00.html`; `SHA256SUMS.txt` is the fourth file. Check those names, the expected version and that each archive contains the trial sources and instructions. Do not ship hosts, DPF, private audio or unreviewed third-party fixtures in that source package.
- Run `python scripts/check_release_archive.py build/candidate-package --reproduce` on the exact committed candidate. This checks every archive file and its executable bit against Git, verifies the standalone POC and checksums, and independently replays the archive bytes with the local Git toolchain. Preserve evidence and package digests separately. Local preparation does not create a public release or activate the future GitHub download URLs; use the separately provided local files until publication is authorized.
- Only after publication is authorized and the integrated candidate passes: the [release workflow](../.github/workflows/release.yml) handles the new tag, verifies checks, builds and marks the candidate as a prerelease without replacing Latest. After that run, re-download all four assets, check their SHA-256, the tag's commit and the unchanged stable Latest.
