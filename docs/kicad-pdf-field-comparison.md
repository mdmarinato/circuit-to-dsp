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
available here. This limited bench has one exact external pair and focused
controls, not the planned 12 paired / 8 negative cross-tool comparison.
No third-party PDF or XML bytes are committed.
