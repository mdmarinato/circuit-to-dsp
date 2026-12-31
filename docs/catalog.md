# Schematic sources

[Circuit2DSP](../README.md) · [Documentation](README.md)

Barton Musical Circuits is the primary source for the Circuit2DSP conversion catalog. Pick individual modules from its master list, in any order, and create a record only when work starts. Other sources and the Monotron are secondary references. [Machine-readable catalog](../database/schematic-sources.json) · [Real-file intake checks](#real-file-intake-checks)

See the [external research and test bank](source-test-bank.md) for verified case records and prototype gates.

Start with native schematics when available. Link PDFs, photos and verified transcriptions to the same design and revision. For each collected item, record the source URL, source revision or archive date, SHA-256, format, author, reuse terms and the evidence for those terms. Keep an OCR transcript tied to its input image and record whether a person verified it.

Entries marked `unreviewed` are links for consultation. Collection for republication or training requires an item-level rights review. Keep independently verified circuits and their derived renderings together when assigning training and evaluation splits.

The [source-completeness policy and first complete-graph pilot](source-completeness.md) distinguish exact source pin coverage from partial stage examples and physical fidelity. The catalog includes an explicit complete-source-only filter.

## Circuit records

Use `database/circuits/<id>/record.json` and a dedicated section in this guide for each design revision. Link only the exact manuals, photos and audio used for the module in work. For a simulation, start with the [RC low-pass record](../database/circuits/rc-low-pass/record.json). Set the functional category and mode under `studio`. Put one complete netlist between `.netlist` and `.end`. Enable `spice` only for reviewed AC decks with an OUT terminal. Place additional models, netlists, validation evidence and redistributable audio in the corresponding circuit directory as needed.

Every listed circuit needs a source file. Set `source_asset` to the publisher's public HTTPS file or a tracked file in `examples/` or `fixtures/`. For modules whose original is the manual, use `documentation.url`. The Inspector shows the file under **Overview → Open source file**. A Circuit2DSP-authored netlist must match the nominal Studio entry.

Run `python scripts/build_library.py` in the development environment after editing records. Commit the generated `web/library.js` alongside them. The script measures the marked netlists using libngspice. CI rebuilds the index in memory, compares numerical references and tests each marked model against compiled Vult. The hosted app reads the index without installing ngspice on the server.

For a physical module, use the [BMC011 record](../database/circuits/bmc011/record.json) as the version 1 template.

- **Identity and origin** use separate fields for `id`, `name`, `designer`, `type`, `source_id`, and `site`. Record the official ID, project name, source category and master index in `source_listing`.
- **Media** use `photo` and `documentation`. Add `reference_audio` only when original demos are available. The example and conversion can run with a generated test input regardless of demo availability. Record each original URL, local relative path, checksum and available reuse terms. Store consultation copies under the circuit's ignored `local/` directory. The Studio links to the originals.
- **Conversion** records the input matching method, repo-relative SPICE and Vult paths, and the local WAV path and stimulus settings. Keep the Vult model, runnable SPICE deck and render command tracked. The Studio renders the WAV from the compiled Vult model.
- **Validation** records independent results for pin audit, simulation, Studio upload/playback, automatic topology extraction and paired physical audio. Use `passed` or `pending` with links to evidence and the test input.
- **Studio listing** uses `example.listed` and `example.status`. Use `reference` for a working example still in testing. The Studio lists a `validated` entry only after all five checks pass. Register its conversion in `ConverterHandler.circuit_examples` to make it playable.

The [registered-source utility expansion](source-catalog-scoped-utilities.md) adds six ideal fixed-output references from BMC037, BMC067, BMC068 and BMC074. These are deliberately not whole-module or physical validations.

The BMC011 record links to the front-panel photo, manual and three original demos. These files are excluded from the source archive. The generated preview can be rebuilt with `python scripts/check_bmc011.py --audio-dir database/circuits/bmc011/local`.

## Real-file intake checks

The files below were submitted to the local Studio circuit-graph endpoint with intake details enabled. SHA-256 fingerprints identify the versions tested. The original files were fetched for the check and are linked below.

### Verified source paths

- The CatGirl Synth index links both CGS48 and CGS52. Their project pages link the board photo and schematic served by the wiki's image CDN. [CGS index](https://sdiy.info/wiki/CatGirl_Synth) · [CGS48 project](https://sdiy.info/wiki/CGS_VCO) · [CGS52 project](https://sdiy.info/wiki/CGS_simple_wave_folder)
- The Haralds Werk VCO index links the two projects, whose pages embed their respective PNG schematics. [VCO index](https://haraldswerk.de/index_VCO.html) · [VCO III/IV](https://haraldswerk.de/VCO/VCO_III_IV/VCO_III_IV.html) · [Harmonic Oscillator](https://haraldswerk.de/VCO/Harmonic_Oscillator/Harmonic_Oscillator.html)
- The Barton synth module index links to each module directory, which provides its `documentation.pdf`. [Module index](https://www.bartonmusicalcircuits.com/synthstuff.html) · [4046 Shaper](https://www.bartonmusicalcircuits.com/4046/index.html) · [Waveform Animator](https://www.bartonmusicalcircuits.com/saw/index.html)

### Intake results

| Source and sample | File | Intake result |
| --- | --- | --- |
| [CatGirl Synth CGS48 VCO board photo](https://sdiy.info/wiki/File:Cgs_photo_cgs48_vco.jpg) | JPEG, 600 × 209 | Preview opened. A board photo requires a matching schematic or verified netlist. |
| [CatGirl Synth CGS52 Simple Wave Folder schematic](https://sdiy.info/wiki/File:Cgs_schem_cgs52_folder.gif) | GIF, 337 × 227 | Preview opened with manual review available. |
| [Haralds Werk VCO IV, diagram A](https://haraldswerk.de/VCO/VCO_III_IV/VCO_IV_401_A_schematic.png) | PNG, 1200 × 827 | Preview opened with manual review available. |
| [Haralds Werk Harmonic Oscillator, diagram A1](https://haraldswerk.de/VCO/Harmonic_Oscillator/VCO_Harmonics_110_A_schematic_01.png) | PNG, 1200 × 828 | Preview opened with manual review available. |
| [Barton 4046 documentation](https://www.bartonmusicalcircuits.com/4046/documentation.pdf) | PDF, six pages | Page types identified and the first raster page previewed. No circuit exported. |
| [Barton Saw documentation](https://www.bartonmusicalcircuits.com/saw/documentation.pdf) | PDF, six pages | Page types identified and the first raster page previewed. No circuit exported. |

These six files exercise intake and preview. A separate controlled RC scan verifies image proposal, wire review and Vult export. The six external circuits remain recognition targets.

| Sample | SHA-256 |
| --- | --- |
| CGS48 | `72902e5bf8e252ca9bef1f3b4774587ffb80996f98c7cb273b8d7a46f116603f` |
| CGS52 | `c9662e7e1fac7d9db67fca6dcef5abc6741edb44904c66dfe64139fe96ab21ee` |
| VCO IV A | `f48717f999fa3b2055f9a847fdd6754219a5feeb4068b00b065fc6f6919f1fa0` |
| Harmonic Oscillator A1 | `795e360bad23255d75b47ac2e656a2dd5dc27cd0b4c903dd180f49126be2ba0f` |
| Barton 4046 | `5e74d874fa6ddc2300a8e80934b3c19cfd439384a67debb42efdd59b9f002685` |
| Barton Saw | `b28df70e9a4a30c0a59aa4bf2ac4c25da1956ca74bc7d3fda2439e84a0226060` |
