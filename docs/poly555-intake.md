# Oskitone POLY555: preserve the hierarchy

The [pinned source](https://github.com/oskitone/poly555/tree/6e64cc3cbc8631b170cc02510fa27aacf938bbbd/kicad)
is the original legacy KiCad design. Its [source and license notes](https://oskitone.github.io/poly555/source-and-license/)
describe attribution and share-alike requirements. No schematic, generated
netlist, audio or model from that project is included here.

In an isolated KiCad 10.0.8 environment, native XML export of the pinned
legacy root completed without an error but listed 22 design sheets and zero
components, nets or pin contacts. Trying the stock symbol-table configuration
also yielded an empty graph. The official upgrade command rejected the
legacy input when run on a copy. The diagnostic does not ascribe this to
one specific library or KiCad version.

The checked-in older `poly_555.net` is not a safe fallback. It names U1 as
an LM386 on the root sheet, whereas U1 under the current oscillator sheet
path is an NE555P symbol. No complete signal topology was obtained.
Circuit2DSP refuses both the legacy drawing and the empty hierarchical export
at intake. See the [two-mount result](evidence/poly555-empty-hierarchy-2026-12-23.json).

The next useful input is a **populated export of the actual source** from a
compatible KiCad setup with matching libraries, preserving sheet instances.
The current conversion path still requires a separately verified single-sheet
input; it must not silently flatten the full instrument or reinterpret the
timer's physical component as a supported ideal model.
