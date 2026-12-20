# Repository layout

[Circuit2DSP](../README.md) · [Documentation](README.md)

| Path | Contents |
| --- | --- |
| [`app.py`](../app.py) and [`web/`](../web) | Studio HTTP server and browser code |
| [`circuit2dsp/`](../circuit2dsp) | Schematic intake, graphs, circuit models and audits |
| [`circuit2vult/`](../circuit2vult) | Verified automatic conversion CLI and experimental extraction stages |
| [`database/`](../database) | Schematic source catalog, audits and references |
| [`examples/`](../examples) and [`fixtures/`](../fixtures) | Sample inputs and regression cases |
| [`plugins/`](../plugins) | Native plugin sources and host checks |
| [`downloads/`](../downloads) | Versioned release notes and checksums |
| [`scripts/`](../scripts) and [`tests/`](../tests) | Build, audit and test tools |

## Compare two recognition runs

Download the `verification-reports` artifact from each GitHub Actions run into separate folders, or save the JSON files from two runs of `make recognition-report`. Keep generated reports in the ignored `build/` directory. This comparison only needs Python.

```sh
python scripts/compare_scans.py build/before/independent-scans.json build/after/independent-scans.json
```

Read the primary and additional layouts separately. OCR still uses supplied anchors. A reviewed export also has supplied labels. The command reports each changed case and exits with status 1 for any lost exact export, failed review or unsafe acceptance. A gain on another drawing cannot cancel a regression. Status 2 means the reports could not be compared. Check the input hashes, expected pins and values, anchors and case sets. A changed OCR environment is reported separately.

## Project map

[Inspection](../circuit2dsp/inspection.py) serves one page per request through `POST /schematic-review?page=1`. [Studio](../web/inspection.js) displays the provisional graph separately from the simulation graph. The JSON download omits the image.

[AC review](../web/ac-review.js) posts the UTF-8 review followed by the original file to `POST /schematic-ac`. Studio sends the UTF-8 byte count in `Content-Type: application/octet-stream; review-bytes=N` so it survives the public Worker. Direct clients may still use `X-Review-Bytes`. Supply exactly one length, up to 64 KiB. The server checks the digest and confirmation before starting the [validator](../scripts/review_ac.py) in a separate process with a 60-second timeout. The validator reads the drawing again and generates the circuit only from observed pins and checked numeric inputs. It returns validation data and source together on success. Temporary files are scoped to the request.

| Path | Purpose |
| --- | --- |
| `app.py`, `circuit2dsp/converter.py`, `circuit2dsp/circuit_graph.py` | HTTP routes, PDF ingestion, shared netlist graph and RC code export |
| `circuit2dsp/vector_rc.py`, `circuit2dsp/rc_ladder.py`, `circuit2dsp/second_order.py` | Vector RC recognition, wire tracing, and two-stage RC export with an optional variable resistor, RLC and Sallen-Key export |
| `circuit2dsp/circuitjs.py`, `scripts/passive_scan.py` | Passive text drawings and coordinate-free raster proposals |
| `circuit2dsp/board_reference.py`, `web/references/` | CGS26 reference matching and shared Vult models |
| `circuit2dsp/passive.py` | Graph-based Vult generation for passive and feedback networks |
| `circuit2vult/automatic.py`, `circuit2vult/validate.py` | CLI export gate, independent netlist comparison and electrical measurements |
| `circuit2dsp/wdf.py`, `circuit2vult/wdf.py` | Passive circuit reduction, C++ generation and compiled wave digital filter checks |
| `scripts/check_kicad_pins.py`, `scripts/compare_symbolic.py` | Cross-format pin audit and independent transfer functions |
| `scripts/report_netlists.py`, `scripts/report_independent_scans.py` | Catalog coverage and raster recognition benchmarks |
| `circuit2dsp/diodes.py` | Shockley junctions on one RC port or two grounded RC shunts |
| `circuit2vult/validate.py` | Measured AC or DC and transient checks for generated and paired local filters |
| `circuit2dsp/vector_kicad.py` | Default-color KiCad RLC and ideal Sallen-Key recognition and pin provenance |
| `web/circuit-studio.html`, `web/studio.css`, `web/audit.js` | Browser solver, Studio layout and session test log |
| `circuit2dsp/monotron_audit.py`, `fixtures/monotron/` | Scoped Korg pin audit, reference annotation and schematic crop |
| `circuit2vult/` | General reference extraction, block classification and Vult generation |
| `examples/`, `fixtures/` | End-user samples and ground-truth inputs for verification |
| `scripts/`, `tests/` | Reproducible lab build, regression tests and browser verification |

## Engineering baseline

| Stage | Current implementation | Coverage and limits |
| --- | --- | --- |
| Intake, extraction, and review | `app.py` and `circuit2dsp/converter.py` connect upload and analysis. `circuit2dsp/vector_rc.py`, `circuit2dsp/vector_kicad.py`, `circuit2dsp/scan_terminals.py`, and `scripts/review_raster_rc.py` interpret geometry, pins, and text in supported workflows. | Tests cover crossings, junctions, rotation, open pins, OCR, and KiCad export variants. Low-resolution and independent layouts exercise alternate values and sources. |
| Circuit graph and generation | `circuit2dsp/circuit_graph.py` reads and serializes the graph. `circuit2dsp/rc_ladder.py`, `circuit2dsp/second_order.py`, and `circuit2dsp/parallel_rc.py` implement bounded families. Experimental `circuit2vult/` extracts parts and nets, classifies blocks, and includes SPICE, MNA, templates, and validation. | Netlists, PDFs, and reviewed graphs have regression cases. General block-level MNA integration is partial. Pultec and LA-2A stages need specific topologies and references. |
| Catalog and listening | `database/circuits/<id>/record.json` stores provenance and verification. `scripts/build_library.py` turns the listed records into `web/library.js`. Studio uses this index for all 15 entries. The legacy `/studio/circuits` endpoint lists only audio reference modules. | BMC011 is the current end-to-end module. The catalog separates verification axes and supports generated stimuli when reference audio is unavailable. |
| Verification and repeatability | `scripts/spice_decks.py` builds reference decks. The Studio tests compare gain, phase, and impulse responses. BMC011 and Falstad have dedicated trials. | The tests cover documented cases and stimuli. The CLI also measures fixed passive examples. Paired hardware comparisons remain open. `make verify` serves local and CI runs. |
