# BMC117 Simple Square VCO — source boundary

The original author project page identifies BMC117, while the five-page documentation cover says BMC116. The title and project URL identify Simple Square VCO, distinct from BMC116 VC Burst Generator. Both original source hashes are pinned. The source describes a PIC12F683 with 20 MHz crystal, nominal 18–3770 Hz range and pitch input nominally 1 V/octave. No program is linked; a PCB/PIC set is mentioned, not a verified standalone firmware source. Neither the firmware nor fitted component behavior is inferred.

The original 120 kΩ/100 kΩ divider gives 5.454545 V from a forced 12 V comparator output before the follower, not the measured terminal voltage. Raster PDF graph and conversion remain refused; independent visual review is not a verified native netlist. See `database/source-revision-audits/bmc117-intake-1099.json`. No author art or protected audio is redistributed; physical 1:1 remains unqualified.

## Visible source roles

The source drawing and parts list reconcile 15 fixed resistors, nine capacitors, three panel pots, one trim, both clamp directions, all 14 quad pins and eight PIC pin appearances. PIC pins 4 and 5 have visibly unwired stubs; the trim upper end is similarly drawn unwired. This does not prove native no-connects. The power connector lacks native numbered contact attribution, and the source board artwork explicitly omits the ground plane. The regulator drawing 7805L and BOM 7805 TO-92 are preserved separately. See `database/source-revision-audits/bmc117-visible-roles-1100.json`.
