# KiCad multi-sheet PDF fields: local comparison

Use an independently exported KiCad XML as the literal field oracle for a
PDF from the same project and revision:

```sh
python -m circuit2dsp.pdf_field_compare project.pdf project.xml > review.json
```

Each matched field row gives a sheet path, case-sensitive component reference,
PDF page number, and one or more existing annotation rectangles. Coordinates
are PDF points from the top left, not screen pixels. To locate a field, go to
the reported page and inspect its rectangle against the symbol. Different
units can legitimately share a reference on the same sheet. An agreement
means the named XML field has the same visible popup metadata, not that
both file versions are authenticated or their nets agree.

The comparator accepts the bounded, literal subset of KiCad's property popup
annotations. It reads them as data without running JavaScript or visiting
datasheet URLs. It uses printed sheet paths, not page order, and rejects
duplicate page paths and conflicting locations rather than guessing.
Malformed annotation actions cannot supply fields to either parser; a page
the PDF library cannot normalize is flagged. Duplicate XML structural
elements or field values are refused before a report is emitted.
A declared XML revision must match the printed PDF revision before any
fields on that page can be matched. If the XML has no revision, literal
field matches do not establish revision identity. This does not cover
PDFs with omitted title blocks or same-name sheet instances with indistinguishable
printed paths; use native XML IDs for those. Only Value and Footprint are
compared, and an omitted field is not inferred from drawing text.

This is a review-only CLI. It does not alter Studio intake, infer pin
connectivity, integrate with PDF-to-DSP conversion, or mark export ready.

## Measured qualification

- KiCad 10.0.8 fresh XML and PDF from the [pinned Eddy VCO Maximus project](https://github.com/eddybergman-rgb/VCO-MAXIMUS/tree/5c6b168b16b86b67bf1f9d189a9a20048e8ccf2e):
  4/4 paths, 211/228 fields located (101/114 Values and 110/114
  Footprints), 17 missing, no conflicting fields. The existing PDF
  symbol-properties reader matched 0/114 values on this sample because it
  expects only Reference and Value in the popup.
- Three navigation spot checks, U1 and R38 on page 2 and J4 on page 4,
  returned in-page rectangles, each matching one original KiCad annotation.
  These are coordinate checks, not a browser/PDF reader usability test.
- Fresh export of the same project with `--exclude-pdf-property-popups`:
  0/228 fields matched. A withheld revision comparison using the tagged
  PDF and a changed XML revision: 0/228 fields matched, four page revision
  flags. Both retain no export authority. Untagged historical PDFs remain
  outside this bench.
- Owned fixtures cover repeats on different sheets, reordering, dropped
  metadata, conflicting value, mismatched revisions, duplicate pages and
  malformed actions/XML. Timing for one local full positive run: 0.706 s
  for four pages, not a p90 measurement.
- Exact run digests: PDF SHA-256
  `02601a5399af86fcdc29d75851c2c2620db9a4df7083986278ea42233e2c5895`,
  XML SHA-256
  `8ab99e8cedb08ed57993c9f6f7485b1fe70bd124cc3586b71736690bec8bf85e`.
  Fresh KiCad exports include changing metadata and may have different digests.

The pinned [KiCad PDF viewer index](https://gitlab.com/damped/kicad-pdf-viewer/-/blob/bcc2774af0bf5236fa1ba7ead9fdc36bb5be8c6c/crates/kicad-pdf/src/index.rs)
is a separate comparison target for page/sheet/symbol hotspots, not a topology
source. **kpv execution missing**: no offline executable or cached build was
available here. This limited bench has two exact external pairs and focused
controls, not the planned 12 paired / 8 negative cross-tool comparison.

### Independent repeated-sheet control

The [official KiCad complex hierarchy demo](https://github.com/KiCad/kicad-source-mirror/tree/31ab276aaf5459be49475aab03509cb1b91a269e/demos/complex_hierarchy)
reuses one child schematic file twice with distinct paths. Its
[pinned license notice](https://github.com/KiCad/kicad-source-mirror/blob/31ab276aaf5459be49475aab03509cb1b91a269e/LICENSE.README#L377)
applies CC BY-SA 4.0 to the KiCad demo files. Report uses aggregate
measurements and digests only; no demo assets are redistributed. The source
hashes, then exact generated files, were frozen before evaluation:

| File or control | SHA-256 |
| --- | --- |
| `complex_hierarchy.kicad_sch` | `f39d952eb2d1ceaa87168b483b2e032daf6ae6ae6d77509d46bd380b086c9753` |
| `ampli_ht.kicad_sch` | `15202c28ba867d60cefa92d613fee7e697b6db3ec5e14293d6910ffc6aa95261` |
| KiCad 10.0.8 PDF | `5bcbd6382061da674ab161d01d7dbd3a9e7ca225526655f51cd7a41a18a3cfe0` |
| KiCad 10.0.8 KiCad XML | `e06b37797b18d8495c858cb250c82b84eed2baddc184e3118cc0cf064eaf1e23` |
| Official PDF export without property popups | `bd2b9d338e45da5636e2eb5a71ae2fa1045645d5583795b04b66cbcd9aa423d1` |
| Exact one-value XML mutant | `38732a5100f0baa1dce0245e4e07666f5e3960f1b012ca0d3b43bc8594f1f717` |

The predeclared gates were 3/3 paths, at least 80% literal field coverage,
no matches on the no-popup export, and exactly one mismatch after one
known XML value change. Result: 3/3 unique paths, 132/136 fields (97.1%):
66/68 Values and 66/68 Footprints; the legacy reader found 0/68 Values.
The omitted fields belonged to two split-unit parts; no substitutes were
guessed. No-popup export returned 0/136 fields; changing only the root
C1 XML Value from its exported value to the sentinel returned one mismatch,
without a box for the mismatched field. The repeated child schematic tests
path identity, not repeated reference designators (the demo annotates
globally distinct components). Neither the positive nor the controls can
set connectivity or export readiness.

No third-party PDF or XML bytes are committed.
