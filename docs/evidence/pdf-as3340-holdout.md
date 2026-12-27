# AS3340 KiCad PDF field holdout

This local, review-only bench uses the unmodified
[AS3340 VCO schematic](https://github.com/mohoyt/as3340_vco/blob/6a99a37a1d5c187e6c8ac0f35fed1b12cf958e5d/3340_vco.kicad_sch)
and its [CERN-OHL-P-2.0 license](https://github.com/mohoyt/as3340_vco/blob/6a99a37a1d5c187e6c8ac0f35fed1b12cf958e5d/LICENSE).
The schematic SHA-256 is
`c89144863f77482201de2af62c05250ff684a3b5d042e8ee10b9a651568d4428`.
This is a new VCO design for this comparison, not a new independent
publisher: the broader research already includes this author's 2600ish VCF.

## Frozen criteria

- Export the source as-is with KiCad 10.0.8 to XML and to two PDFs
  (normal and component popups disabled). Do not edit the circuit or values.
- Use Poppler for sheet paths and pypdf for hotspot bounds and literal
  annotations. Require equality with the product by sheet, reference,
  field, result and box. The normal PDF must match at least 80% of the
  literal XML value and footprint fields, with zero conflicts.
- The disabled-popups control must retain the same sheet path and match
  zero fields. Neither export may establish connectivity or DSP readiness.
- If the existing runner cannot handle a document, record the blocker;
  do not edit the circuit or change thresholds to qualify this sample.

No third-party source or generated drawing is added to the repository.
This is not Gate 8 oscillator qualification: there is no frozen independent
electrical model and startup comparator for the AS3340 module here.

## Observed result: not qualified

The [receipt](pdf-as3340-holdout.json) records a sheet-path disagreement,
so this design does not count toward the qualified corpus. The clean PDF
had 134/136 literal matches in the independent Poppler/pypdf reference;
the product correctly declined to assign all 136 fields when it could
not resolve the sheet. With popups disabled, neither comparator matched
any fields, but the product still did not resolve the sheet.

Poppler's position-aware layout places the sheet path `/` on its own
footer line. The product's pdfplumber text extraction merges the sheet
label with the zone border and adjacent file label on this page. It then
treats the whole line as a path. Do not work around this by assuming the
root sheet or stripping arbitrary text after a slash. The follow-up is to
test geometry-based footer segmentation on a separate owned fixture,
including duplicate labels and a fake label in the drawing area, then
verify with a different unseen project. No parser was changed in this
bench.

## Regression replay after the reader change

A later implementation uses the aligned File, Size, Sheet and Rev labels
of the standard title block and reads each local text run. An owned PDF
test verifies that a misleading canvas label and a distant border mark
on the same baseline do not supply identity. A missing or duplicate
anchored sheet label and a wrong revision still refuse field matching.

On the exact same AS3340 PDF/XML bytes, the revised reader matched
134/136 fields with the independent geometry and found 0/136 with popups
disabled, retaining the root sheet in both. The older eight regression
reports remained byte-identical. The original diagnostic receipt above
is unchanged; AS3340 is now a regression example, **not an unseen pass**
for the updated implementation.
