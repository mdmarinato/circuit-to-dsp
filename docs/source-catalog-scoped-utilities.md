# Registered source expansion: Barton ideal utility stages

Six playable Studio reference entries from **four** Barton Musical Circuits designs: two existing test-bank cases and two selected from its already registered master index. They are deliberately marked `reference`, not validated physical modules. The original drawings were inspected in private scratch, with SHA-256 matching the [registered case bank](../database/schematic-test-cases.json); no publisher artwork or audio is included.

| Studio entry | Source and scope | Independent nominal signed gain |
| --- | --- | --- |
| [BMC037 single follower output](../database/circuits/bmc037-follower/record.json) | [Eurobuffer manual](https://www.bartonmusicalcircuits.com/eurobuffer/documentation.pdf), 2015-09-28, page 3, IC1C pins 10/9/8 and R1 = 1 kΩ. Ideal unity source, one plugged input, one 100 kΩ load. | 100/101 |
| [BMC067 single inverter channel](../database/circuits/bmc067-inverter/record.json) | [Quad Voltage Inverter manual](https://www.bartonmusicalcircuits.com/4hp/4invert/documentation.pdf), page 2, IN1 to OUT1 through 100 kΩ input, 100 kΩ feedback and 1 kΩ isolation, ideal amplifier and declared 100 kΩ load. | −100/101 |
| [BMC068 negative output](../database/circuits/bmc068-negative/record.json) | [Unity Mixer manual](https://www.bartonmusicalcircuits.com/4hp/unitymix/documentation.pdf), page 2, IN1 to negative output, IN2–IN5 unplugged, ideal amplifier and declared 100 kΩ output load. | −100/101 |
| [BMC068 positive output](../database/circuits/bmc068-positive/record.json) | Same source, with the second inverting stage, IN2–IN5 unplugged. | +100/101 |
| [BMC074 negative output](../database/circuits/bmc074-negative/record.json) | [Attenuate, Offset Invert manual](https://www.bartonmusicalcircuits.com/attoffinv/Documentation.pdf), page 2, channel 1 negative output through 1 kΩ. Ideal fixed attenuation pot fully clockwise, offset pot centered, 100 kΩ load. | −(100/47) × (100/101) |
| [BMC074 positive output](../database/circuits/bmc074-positive/record.json) | Same source, channel 1 second 100 kΩ/100 kΩ inverting stage and 1 kΩ output resistor; same settings and load. | +(100/47) × (100/101) |

The BMC037 manual text and schematic agree that the TL074 follower feeds individually isolated 1 kΩ output branches. The model omits the other two outputs and other three channels; their load does not alter the declared ideal source. BMC074's centered 100 kΩ offset pot sees two 47 kΩ rail feed resistors, giving an AC Thevenin resistance of (47 kΩ + 50 kΩ)/2 = 48.5 kΩ, followed by the 100 kΩ summing resistor. The centered offset is zero for symmetric ideal rails; no nonzero offset/DC rail behavior is claimed. The independent test retains the two pot halves, both feed resistors and both loaded output stages instead of sharing the catalog's equivalent network. Names and card notes explicitly identify ideal fixed-output references.

BMC067 pin 2 is its first channel's inverting summing node, pin 3 is grounded, and pin 1 is the amplifier output before the isolation resistor. The four independent signal channels share a physical package and supply but not the scoped ideal signal path. The BMC068 first amplifier sums five input arms, each with a 100 kΩ ground shunt and 100 kΩ summing resistor. The four unplugged inputs each present 200 kΩ to ground from the ideal summing node; their exact parallel equivalent is 50 kΩ. The independent SPICE reference retains all four individual branches and both loaded output paths. The entry intentionally does not claim arbitrary five-input Studio playback.

## Reproduce

```sh
python -m unittest tests.test_source_catalog_utilities tests.test_schematic_test_bank
python scripts/build_library.py --check
make catalog-check
```

The independent reference checks 20 Hz, 1 kHz and 20 kHz without frequency warping (these are static ideal circuits), plus signed compiled Vult samples against analytical gain and ngspice. The standard catalog audit independently compares compiled impulse response against the netlist over 64 points (20 Hz–20 kHz, 48 kHz, mapped AC; limit 0.001 dB/0.01°). Each intentionally mutated resistance must disagree with the original reference even if the modified circuit agrees with its own SPICE deck. Test inputs are synthetic voltages. No physical device, finite TL074 bandwidth/slew/clipping, full pin audit, automatic image conversion, jack normalisation, control sweeps, or paired hardware capture has been qualified. The previously recorded full-module review refusals remain historical evidence.

## Results (software only)

Checkpoint 165 catalog audit passed **29/29 automatic exports** and all five reviewed-model checks across 18 Studio entries (previously 15). Maximum gain mismatch for the three new compiled models was respectively 8.686e-9 dB, 3.303e-8 dB and 5.040e-8 dB, with zero measured phase error against the ideal reference. All three initial independent signed waveform and wrong-resistance controls passed. Checkpoint 166 passed **32/32 automatic exports** and all five reviewed models across 21 Studio entries. The BMC067 and BMC068 negative/positive outputs had maximum gain mismatch 1.738e-8, 3.475e-8, and 5.212e-8 dB respectively, zero measured phase error, and all independent signed waveform and resistor mutation controls passed. The browser executable was absent locally, so this is not a real-browser or commercial-host qualification.

## Full ideal jack-matrix diagnostics (checkpoint 167)

BMC037 now has an independent explicit zero-volt jack-contact SPICE oracle using all 12 separate isolation resistors. All 16 jack masks are classified: eight masks with a plugged leftmost input have a fully defined route, while the eight masks with a floating first input refuse full-circuit qualification rather than inventing a zero value. All 20 active-input bases across the eight rooted masks were tested, each at three frequencies and three independent load values (10 kΩ, 100 kΩ, 1 MΩ), yielding 720 output/reference observations. Three actually compiled Vult stage kernels were evaluated on synthetic bipolar input streams, including simultaneous independent activations; a wrong route fails against the oracle.

The BMC068 diagnostic explicitly wires all five jack arms and both loads. It checks every one of the 32 patch masks using 80 active-input basis combinations plus the all-unplugged zero case, each at three frequencies and both output polarities (486 observations). The independently measured matrix response is compared with the two actual compiled mono stage kernels applied to the sum of separately defined bipolar inputs. Dropped-input and inverted-output controls disagree. The absolute comparison bound is 1e-7 V/V or V for these small ideal stimuli.

These are independent ideal routing and linear superposition checks. The reference catalog still offers scoped mono stages; the diagnostic does not claim a shipping five-input/two-output or twelve-output ABI, finite TL07x electronics, actual jack contact imperfections, source extraction or physical hardware. Reproduce with `python -m unittest tests.test_bmc037_normalisation tests.test_bmc068_mixer_inputs`. All 5 full-device validation gates retain their existing states.

## BMC074 loaded gain/offset control sweep (checkpoint 168)

The independent source oracle retains the two 47 kΩ supply-feed resistors, both actual 100 kΩ potentiometer arms, the 47 kΩ input summing resistor, 100 kΩ offset and feedback arms, the second unity inverter, and both independently loaded 1 kΩ output branches. At both potentiometer endpoints the wiper contact is an exact zero-volt short. The declared symmetric ±12 V rails and ideal amplifiers are not a measurement of rail, clipping or TL074 dynamic behavior.

The compiled **diagnostic** uses a separately derived loaded Thevenin equivalent for each pot; the source oracle does not share that reduction. All 25 pairs of positions (0%, 25%, 50%, 75%, 100%) were compared at both signed outputs, over 201 DC input values and eight bipolar PWL samples per pair: 10,050 DC and 400 PWL comparisons. Actual compiled Vult affine values, independent SPICE and the analytical predictions agree within the declared 1e-7 V absolute bound. The wrong offset direction and wrong input summing resistance each disagree by more than 0.1 V; the centered offset/full gain position agrees with both existing compiled catalog entries. All tested diagnostic voltages are inside ±12 V, which does not establish real amplifier headroom.

Reproduce with `python -m unittest tests.test_bmc074_affine_controls`. The 50 signed, position-dependent affine diagnostic kernels are not a shipping real-time control surface or full two-channel module. Automatic schematic topology, native multi-control ABI, finite TL074 behavior, and paired physical measurements remain pending.

## Next gates

Implement and verify explicit BMC037 jack-normalisation states, independent multichannel/fan-out loading and finite TL074 behavior, then BMC074 potentiometer positions, bipolar DC offset and headroom. Extend BMC067 to independently driven four-channel outputs and BMC068 to five explicit simultaneous inputs with both outputs, preserving correct signs and loading. Continue the existing source bank with exact revision and source-use terms before adding additional scoped entries; never treat a partial reference as a whole design.
