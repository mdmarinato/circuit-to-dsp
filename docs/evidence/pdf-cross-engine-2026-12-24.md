# KiCad PDF hotspot cross-engine rehearsal

Scope: field and hotspot geometry only, no connectivity or export.
Compare the existing Circuit2DSP CLI to independent Poppler text extraction,
pypdf annotation decoding and native KiCad XML. Use the already documented
KiCad complex and flat hierarchy projects at source
`31ab276aaf5459be49475aab03509cb1b91a269e`, only locally. This adds an
independent engine, not new project authors or kpv evidence.

Predeclared: both clean pairs must agree on all sheet/ref/field outcomes,
page assignments and rectangles at 0.001 PDF point resolution. The reported
coverage must be at least 80% per design, with no mismatches or ambiguities.
Fresh no-popup KiCad exports must retain the same sheets but report zero
matches. A separate PDF export omitting page 2 must mark its printed sheet
missing, never reuse the next page for its fields, and keep all other
fields and page assignments accurate. Every report must retain
`connectivity_verified: false` and `export_ready: false`.
Use original drawing sheets, unrotated pages with origin at (0,0), and
the standard PDF export profile. These commands do not test a PDF viewer.

## Reproduction

The criteria were committed before running the comparison (`73d9b92`).
Use [the official pinned demo layouts](https://github.com/KiCad/kicad-source-mirror/tree/31ab276aaf5459be49475aab03509cb1b91a269e/demos).
Install the ordinary Circuit2DSP PDF review dependencies, KiCad 10.0.8,
Poppler (tested with pdftotext 25.03.0), and pypdf 6.21.4 (test-only).
In a trusted local checkout, set `DEMOS` to that revision's demos directory
and `EXPORTS` to a separate absolute writable directory, then run:

```sh
mkdir -p "$EXPORTS"
for design in complex_hierarchy flat_hierarchy; do
  input="$DEMOS/$design/$design.kicad_sch"
  kicad-cli sch export netlist --format kicadxml -o "$EXPORTS/$design.xml" "$input"
  kicad-cli sch export pdf -o "$EXPORTS/$design.pdf" "$input"
  kicad-cli sch export pdf --exclude-pdf-property-popups -o "$EXPORTS/$design-no-popups.pdf" "$input"
  kicad-cli sch export pdf --pages 1,3 -o "$EXPORTS/$design-no-middle.pdf" "$input"
done
python -m scripts.check_pdf_hotspot_engines "$EXPORTS"
```

The independent check uses literal JSON and PDF rectangles, not the
product's popup parser, and only reads annotations as data. It treats
the standard KiCad “Show Page” annotations separately from properties.
No generated upstream PDF, XML, schematic or source code is committed.

## Observations

| Design | Full export matches | Without popups | Without page 2 |
| --- | ---: | ---: | ---: |
| complex hierarchy | 132/136 | 0/136 | 76/136 |
| flat hierarchy | 126/128 | 0/128 | 16/128 |

All 792 field statuses compared identically (including misses), with
no conflicting or ambiguous rows. Every matched rectangle agreed to
0.001 PDF point resolution. Omitting page 2 in each PDF left the next
sheet's annotations correctly attributed and updated its PDF page number.
In both omitted-page exports only the expected sheet path was missing.
All six reports withheld connectivity and export authority.

Two runs on identical files gave byte-identical
[receipt JSON](pdf-cross-engine-2026-12-24.json), SHA-256
`5a2fc7ae55e1d604e389d0b1da90e191451109b5005534e684451319fa6220c3`.
The existing nine field-comparison unit tests also passed.
The receipt fingerprints these generated inputs; new PDF exports may
have different timestamps. This did not execute kpv, open a viewer,
introduce new designs, or close Gate 7.
