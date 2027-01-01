# BMC117 Simple Square VCO — source boundary

The original author project page identifies BMC117, while the five-page documentation cover says BMC116. The title and project URL identify Simple Square VCO, distinct from BMC116 VC Burst Generator. Both original source hashes are pinned. The source describes a PIC12F683 with 20 MHz crystal, nominal 18–3770 Hz range and pitch input nominally 1 V/octave. No program is linked; a PCB/PIC set is mentioned, not a verified standalone firmware source. Neither the firmware nor fitted component behavior is inferred.

The original 120 kΩ/100 kΩ divider gives 5.454545 V from a forced 12 V comparator output before the follower, not the measured terminal voltage. Raster PDF graph and conversion remain refused; independent visual review is not a verified native netlist. See `database/source-revision-audits/bmc117-intake-1099.json`. No author art or protected audio is redistributed; physical 1:1 remains unqualified.

## Visible source roles

The source drawing and parts list reconcile 15 fixed resistors, nine capacitors, three panel pots, one trim, both clamp directions, all 14 quad pins and eight PIC pin appearances. PIC pins 4 and 5 have visibly unwired stubs; the trim upper end is similarly drawn unwired. This does not prove native no-connects. The power connector lacks native numbered contact attribution, and the source board artwork explicitly omits the ground plane. The regulator drawing 7805L and BOM 7805 TO-92 are preserved separately. See `database/source-revision-audits/bmc117-visible-roles-1100.json`.

## Conditional pitch-control DC boundary

Original 100 kΩ panel tracks and 100 kΩ/1 MΩ/100 kΩ summing resistors, the 150 kΩ plus 0–25 kΩ trim path and two 100 kΩ feedback paths were independently evaluated through loaded-track Thevenin expressions and numerical nodal current balance. All 144/144 ideal DC comparisons pass; 33 raw values exceed +5 V and 31 fall below 0 V before clamp effects, preserved as raw boundary observations. The 1 V/O analog path gain spans 0.571429–0.666667 V/V. The loaded half-position coarse control differs by 0.5 V from an unloaded approximation. These are electrical wiper fractions, not knob taper or ADC codes; the actual firmware pitch law, real clamp state and headroom remain unknown. See `database/source-revision-audits/bmc117-pitch-control-1101.json`.

## Pitch filter AC boundary

The original 100 kΩ/1 nF active feedback and 1 kΩ/10 nF passive path give ideal unloaded pole frequencies of approximately 1.592 kHz and 15.915 kHz. Using an imposed small-signal source, inactive clamp branches, finite ideal gain and independent closed-form transfers, 60/60 ngspice comparisons pass within 1e-8 V/V across three source loading cases and two mutations. Omitting the active capacitor changes the ADC-node response by up to 0.868 V/V; omitting the passive capacitor by 0.0868 V/V. Actual TL074 dynamics, clamp capacitance, ADC acquisition and firmware remain outside this test. See `database/source-revision-audits/bmc117-pitch-filter-1102.json`.

## Conditional comparator output boundary

Forced comparator levels from -12 V to +12 V were propagated through the original 120 kΩ/100 kΩ divider, finite ideal follower and 1 kΩ output resistor under three imposed output loads and two buffer input boundaries. All 42/42 ngspice observations agree with the independent DC expression within 1e-8 V. Four terminal cases exceed the author's nominal ±5 V under these imposed levels; they are retained, not interpreted as actual TL074 swing. No oscillator timing, real output drive or PIC program is qualified. See `database/source-revision-audits/bmc117-output-boundary-1103.json`.
