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

## Candidate PIC clock and ADC timing

The [Microchip PIC12F683 data sheet DS41211D](https://ww1.microchip.com/downloads/en/DeviceDoc/41211D.pdf) is pinned to its exact SHA-256. The original 20 MHz crystal is consistent with a candidate HS crystal configuration and a 4.5–5.5 V operating supply; the nominal instruction period would be 0.2 µs. For VREF at least 3 V, FOSC/32 and /64 meet the candidate minimum 1.6 µs TAD; over the full VREF range only /64 meets the 3.0 µs minimum among the six oscillator-divided options. A conversion requires 11 TAD plus acquisition and other overhead. The internal RC alternative is only recommended above 1 MHz during sleep. This establishes conditional clock choices, not actual fuse bits, ADC timing, oscillator period or frequency law. See `database/source-revision-audits/bmc117-pic-clock-1104.json`.

## Joined filters and conditional clamp transients

A forced PWL input drives the source active filter and passive 1 kΩ/10 nF stage with two imposed piecewise-linear clamp parameter pairs. An independent two-state stiff ODE and finite ideal amplifier ngspice deck agree in 8/8 cases (512 frames, 192 kHz, worst 12.693 µV against 100 µV). 490 samples cross the candidate PIC input absolute-voltage boundary of -0.3 V to VDD + 0.3 V under these generic clamp assumptions. This is not a fitted 1N60P curve, actual source impedance, real amplifier, sampled ADC or firmware trace. The flags remain conditional refusals. See `database/source-revision-audits/bmc117-joined-filter-transient-1105.json`.

## Source square-output comparator threshold

The two 100 kΩ resistors create a nominal half-supply threshold at the inverting input. With three imposed rails, three threshold receiver load boundaries and seven forced PIC levels, 63/63 ngspice divider comparisons pass within 1e-9 V. The ideal sign is derived independently from the imposed voltage and divider; one equal-input tie remains unknown, and three forced PIC levels exceed their imposed VDD, flagged separately. None of this tests actual comparator output, offset, recovery, GPIO characteristics or oscillator timing. See `database/source-revision-audits/bmc117-output-threshold-1106.json`.

## Author PCB artwork and wiring

Page 4 identifies a 62 × 40 mm board, 25.4 mm pot and mounting-hole spacing, TL074P, 12F683, 7805L and 20 MHz crystal labels, and all four control labels. Four wirepad labels appear top-to-bottom as GD, O, CV and 1V, with associated sleeve/tip wiring described by the author. The diagram and BOM preserve the 7805L versus 7805 TO-92 label distinction. The author's explicit ground-plane omission means visual copper cannot resolve missing native connectivity or electrical continuity; numbered power connector contacts and fitted components remain unqualified. See `database/source-revision-audits/bmc117-board-roles-1107.json`.
