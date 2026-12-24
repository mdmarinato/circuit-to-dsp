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
