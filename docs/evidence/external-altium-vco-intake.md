# Independently published Altium VCO: two-PDF intake boundary

At [the owner's pinned revision](https://github.com/laura-regan/Voltage-Controlled-Oscillator/tree/90b4eb0b66dc739f801ddb52e44a0a130fad2c95),
the main and control boards have separate Altium design files and schematic
PDFs. Both original schematic PDFs are single-page vectors with selectable
text and no embedded images. The owner's description identifies the analog
oscillator and several waveshaping blocks. Labels and visual geometry alone
do not resolve their inter-board connectivity or device behavior.

Run `python -m scripts.study_external_altium_vco ORIGINAL_PDF_DIRECTORY` with
the two unchanged schematic PDFs at that revision. The script verifies size
and SHA-256 locally before opening Studio intake. No source assets are
bundled here; the inspected tree has no license file or standalone simulation
deck. No Altium file opened, external models executed, or audio generated.

The two boards each returned 422 at graph, analysis, and conversion on
both mounts (12 total). The diagnostic was **Vector RC drawing: unsupported
vector path.** This is our fallback parser's limitation, not a finding that
the original design is an RC circuit, corrupt, or missing connections.
The next useful asset is an author-provided portable netlist with both
board connector mappings and lawful device-model provenance, followed by
an independent frequency-versus-control-voltage and waveform reference.
No automatic synth conversion was established.

## Separate interoperability lead

[RTspice at its pinned revision](https://github.com/thadeuluiz/RTspice/tree/fd565575b42c09a3304b4d0edcffcfd464ec0916)
documents a distinct dialect with explicitly named external input and probe
ports. This is a potentially useful adapter specification, not an untouched
SPICE netlist source. The tree has parser tests but no standalone `.net`
or `.cir` test deck. The project was inspected read-only, not built or run.
