# Schematic sources

Barton Musical Circuits is the primary source for the Circuit2DSP conversion catalog. Pick individual modules from its master list, in any order, and create a record only when work starts. Other sources and the Monotron are secondary references. [Machine-readable catalog](schematic-sources.json) · [Real-file intake checks](intake-smoke-tests.md)

Start with native schematics when available. Link PDFs, photos and verified transcriptions to the same design and revision. For each collected item, record the source URL, source revision or archive date, SHA-256, format, author, reuse terms and the evidence for those terms. Keep an OCR transcript tied to its input image and record whether a person verified it.

Entries marked `unreviewed` are links for consultation. Collection for republication or training requires an item-level rights review. Keep independently verified circuits and their derived renderings together when assigning training and evaluation splits.

## Circuit records

Use `circuits/<id>/record.json` and a dedicated `README.md` for each design revision. Link only the exact manuals, photos and audio used for the module in work. For a simulation, start with the [RC low-pass record](circuits/rc-low-pass/record.json). Set the functional category and mode under `studio`. Put one complete netlist between `.netlist` and `.end`. Enable `spice` only for reviewed AC decks with an OUT terminal. Place additional models, netlists, validation evidence and redistributable audio in the corresponding circuit directory as needed.

Run `python scripts/build_library.py` in the development environment after editing records. Commit the generated `web/library.js` alongside them. The script measures the marked netlists using libngspice. CI rebuilds the index in memory, compares numerical references and tests each marked model against compiled Vult. The hosted app reads the index without installing ngspice on the server.

For a physical module, use the [BMC011 record](circuits/bmc011/record.json) as the version 1 template.

- **Identity and origin** use separate fields for `id`, `name`, `designer`, `type`, `source_id`, and `site`. Record the official ID, project name, source category and master index in `source_listing`.
- **Media** use `photo` and `documentation`. Add `reference_audio` only when original demos are available. The example and conversion can run with a generated test input regardless of demo availability. Record each original URL, local relative path, checksum and available reuse terms. Store consultation copies under the circuit's ignored `local/` directory. The Studio links to the originals.
- **Conversion** records the input matching method, repo-relative SPICE and Vult paths, and the local WAV path and stimulus settings. Keep the Vult model, runnable SPICE deck and render command tracked. The Studio renders the WAV from the compiled Vult model.
- **Validation** records independent results for pin audit, simulation, Studio upload/playback, automatic topology extraction and paired physical audio. Use `passed` or `pending` with links to evidence and the test input.
- **Studio listing** uses `example.listed` and `example.status`. Use `reference` for a working example still in testing. The Studio lists a `validated` entry only after all five checks pass. Register its conversion in `ConverterHandler.circuit_examples` to make it playable.

The BMC011 local folder contains the front-panel photo, exact manual, three original demos and the generated WAV. The generated preview can be rebuilt with `python scripts/check_bmc011.py --audio-dir database/circuits/bmc011/local`.
