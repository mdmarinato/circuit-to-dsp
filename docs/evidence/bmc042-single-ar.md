# BMC042 Single AR

- [Original author project](https://www.bartonmusicalcircuits.com/simplear/index.html).
- [Original dated PDF](https://www.bartonmusicalcircuits.com/simplear/documentation.pdf), 2016-03-07, page 3 schematic and BOM.
- [Pinned intake](../../database/source-revision-audits/bmc042-intake-869.json) and [replay](../../scripts/check_bmc042_intake.py).

The original PIC12F683P pin 5 provides PWM through 33 kΩ and
0.1 µF into a TL072 buffer; pins 6/7 read the decay/attack controls,
pins 2/3 select Loop/Time and pin 4 receives the conditioned input.
The author describes a nominal 2.5 V input threshold, 0–5 V output
and 16× slower time control. The original project page and PDF
contain no firmware source or binary in the registered assets:
PWM frequency, duty sequence and actual state-machine timing are
not reconstructed. The visible drawing has five 0.01 µF
capacitors while the BOM lists three; the installed values remain
unverified. The image PDF graph and conversion refuse (HTTP
422). Physical pin continuity, firmware execution and complete
DSP are unqualified. Only original links and factual review are
stored, not the author PDF or media.

## Visible numbered pin and bus roles (CP870)

[Receipt](../../database/source-revision-audits/bmc042-visible-connectivity-870.json)
and [replay](../../scripts/check_bmc042_visible_connectivity.py) retain
the visible numbered PIC, TL072, regulator, bussed 100 kΩ
array and Eurorack drawing contacts. The bussed five-pin
array's common terminal is ground, and its four branches
go to input, Loop, Time and conditioned PIC input respectively.
There are 68 logical visible incidences excluding the power
connector in the array configuration (three more incidences if
the author's permitted four discrete resistors are used).
The drawing's five 0.01 µF capacitors versus BOM three are
preserved as a discrepancy. The visible plain/Schottky-symbol
diode roles do not establish fitted part identity. No actual
PCB continuity or firmware execution is inferred.

## Conditional PWM output AC filter (CP871)

[Receipt](../../database/source-revision-audits/bmc042-pwm-ac-871.json)
and [replay](../../scripts/check_bmc042_pwm_ac.py) evaluate the
literal 33 kΩ/0.1 µF reconstruction filter, conditional finite
ideal buffer and 1 kΩ output series resistor. Three imposed
PWM source resistances, three output loads and nine diagnostic
frequencies give 81/81 transfer comparisons at 100 nV/V.
The zero-source-resistance time constant is 3.3 ms and ideal
corner 48.229 Hz; substituting 3.3 kΩ produces 0.722 V/V error.
The PWM frequency, driver impedance, LED loading, actual
buffer swing and firmware are not supplied by this small-signal
test.

## Forced PWM reconstruction transient (CP872)

[Receipt](../../database/source-revision-audits/bmc042-pwm-transient-872.json)
and [replay](../../scripts/check_bmc042_pwm_transient.py) compare
the drawn reconstruction RC and buffered output under independently
imposed synthetic 0–5 V PWL pulses. Three hypothetical PWM rates
(250, 1,000, 8,000 Hz), three duties and two source resistances
produce 18/18 8,192-frame traces against the independent first-order
hold RC recurrence (147,456 frames per node; maximum 45.1 nV).
The wrong 3.3 kΩ filter mutation changes a trace by 3.18 V.
These rates, duties and finite transition edges are test stimuli,
not inferred PIC firmware, bit depth, update schedule, measured
driver behavior or actual analog envelope timing.

## Conditional attack/decay ADC filters (CP873)

[Receipt](../../database/source-revision-audits/bmc042-adc-pots-873.json)
and [replay](../../scripts/check_bmc042_adc_pots.py) evaluate both
drawn B100K pots and their individual 0.01 µF wiper filters
under a forced regulator-rail AC stimulus. Five electrical
positions per control, three hypothetical ADC input-load pairs
and seven frequencies give 525/525 two-node comparisons at
10 nV/V. The maximum unloaded position-dependent time constant
is 250 µs; substituting 0.1 µF in the attack path changes a
diagnostic by 0.346 V/V. This uses the visible schematic values
and does not resolve the board/BOM capacitor discrepancy or
establish the PIC sampling aperture, source impedance, firmware
control mapping or actual installed hardware.

## Conditional threshold and switch pull-downs (CP874)

[Receipt](../../database/source-revision-audits/bmc042-threshold-controls-874.json)
and [replay](../../scripts/check_bmc042_threshold_controls.py) use
the visible input/threshold 100 kΩ resistors and two independent
Loop/Time 100 kΩ bus pull-downs. Three forced regulator voltages,
three external inputs, three source resistances and four switch
combinations yield 108/108 four-node DC comparisons at 10 nV
under the explicitly imposed 10 MΩ input loading; the ideal
unloaded threshold is 2.5 V at 5 V. Disconnecting a commanded
Time switch gives a 5 V diagnostic error. The switch voltage
results are not executed firmware or observed ADC/comparator
thresholds.

## Conditional series diode and upper clamp (CP875)

[Receipt](../../database/source-revision-audits/bmc042-clamp-875.json)
and [replay](../../scripts/check_bmc042_clamp.py) isolate the
visible comparator-output series diode, 100 kΩ series and bus
pull-down, and upper diode clamp to the regulated rail. Forced
comparator levels, three regulator voltages and hypothetical
series/clamp drops give 84/84 open/conducting branch comparisons
at 10 nV. In 24 imposed cases the conditioned node is above
the nominal regulator rail, as a forward clamp drop is not
zero. Removing that branch yields 1.86 V error. The forced
diode drops and PIC input load are not fitted device models;
the author's nominal 0–5 V description cannot certify actual
PIC input limits or regulator behavior from these tests.

## Conditional LED and output current budget (CP876)

[Receipt](../../database/source-revision-audits/bmc042-led-load-876.json)
and [replay](../../scripts/check_bmc042_led_load.py) retain the
visible separate 1 kΩ LED and output resistors with an imposed
buffer voltage, a hypothetical LED drop and external load.
Five levels, three drops and three loads yield 45/45 comparisons
to the current-budget equations. Maximum combined demanded
current is 6 mA in these probes; the incorrect 100 Ω LED series
mutation gives a 27 mA current error. The LED drop is not an
identified fitted model and this is not TL072 output-current
compliance or any physical headroom qualification.

## Manufacturer PIC function and acquisition boundaries (CP877)

[Receipt](../../database/source-revision-audits/bmc042-pic-datasheet-877.json)
and [replay](../../scripts/check_bmc042_pic_datasheet.py) pin the
[Microchip PIC12F683 DS41211D](https://ww1.microchip.com/downloads/en/DeviceDoc/41211D_.pdf)
manufacturer edition and compare all eight visible roles to the
candidate device functions. GP3 digital input depends on its
configuration, and GP4/GP5 serving both switch roles depend
on oscillator selection. Actual configuration, oscillator,
PR2 and prescaler remain absent: PWM frequency and resolution
cannot be inferred. The manufacturer's analog-source
recommendation is 10 kΩ, whereas a 100 kΩ ideal pot can reach
25 kΩ unloaded Thevenin resistance; five diagnostic fractions
are above that recommendation. Its visible wiper capacitor
does not by itself establish actual acquisition time or
firmware control mapping. Absolute-maximum stress ratings
are not normal operating qualification.
