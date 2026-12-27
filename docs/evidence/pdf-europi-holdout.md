# EuroPi surface-mount PDF holdout

The [pinned EuroPi surface-mount project](https://github.com/Allen-Synthesis/EuroPi/tree/8a2f5ac00d8af576bf271ed0c9f0ffc25289b18c/hardware/surface-mount)
adds a new independent author and a mixed-signal Eurorack design to the
review-only PDF corpus. The upstream README specifies **CERN-OHL-S v2 for
hardware**, separate from the software and documentation licenses. This
local test does not contribute changes upstream or redistribute their files.

Before checking results: require every printed sheet to match the native
XML project, at least 80% literal Value/Footprint coverage, no ambiguous or
conflicting values, and exact agreement with independent Poppler/pypdf on
each field, assignment and annotation rectangle at 0.001 PDF point. A
second export with property popups disabled must preserve the printed sheet
identity and produce zero field matches. The original drawing and XML
are exported with the same KiCad 10.0.8 installation, with no schematic
fixups or file normalization. No connectivity, converter, measured-board,
or DSP qualification is inferred.

## Reproduction and observations

Using the same dependencies as [the first cross-engine bench](pdf-cross-engine-2026-12-24.md),
set `INPUT` to `hardware/surface-mount/europi-surface-mount.kicad_sch` at
the pinned revision and `EXPORTS` to an absolute writable directory:

```sh
mkdir -p "$EXPORTS"
kicad-cli sch export netlist --format kicadxml -o "$EXPORTS/europi.xml" "$INPUT"
kicad-cli sch export pdf -o "$EXPORTS/europi.pdf" "$INPUT"
kicad-cli sch export pdf --exclude-pdf-property-popups -o "$EXPORTS/europi-no-popups.pdf" "$INPUT"
python -m scripts.check_pdf_hotspot_engines --europi "$EXPORTS"
```

The unchanged schematic SHA-256 was
`e5170cc911a4d6319a37d4ccf975f91e0927bf43974f6a2bc1ae5050144608f8`.
Of 182 literal fields, 176 matched and six had no location (96.7%);
zero conflicted. The control had the same one printed sheet and zero
matches. The two methods agreed on all 364 outcomes and every reported
rectangle. Both reports withheld connectivity and export readiness.
The [receipt](pdf-europi-holdout.json) was byte-identical on rerun, SHA-256
`8cebde46b6a748edc417370a7b9603fc50685a5db3d508041489d92476609ca2`.
The six original dual-engine PDF reports still match their frozen receipt,
and nine field-comparison unit tests passed.

This adds one design and one author to the local representation tests,
not proof of firmware behavior, physical authenticity, other input types,
or completed Gate 7. No generated upstream files are included.
