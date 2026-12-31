# Registered source expansion: BMC037 and BMC074 ideal utility stages

Three playable Studio reference entries from **two** existing Barton Musical Circuits design records. They are deliberately marked `reference`, not validated physical modules. The original drawings were inspected in private scratch, with SHA-256 matching the [registered case bank](../database/schematic-test-cases.json); no publisher artwork or audio is included.

| Studio entry | Source and scope | Independent nominal signed gain |
| --- | --- | --- |
| [BMC037 single follower output](../database/circuits/bmc037-follower/record.json) | [Eurobuffer manual](https://www.bartonmusicalcircuits.com/eurobuffer/documentation.pdf), 2015-09-28, page 3, IC1C pins 10/9/8 and R1 = 1 kΩ. Ideal unity source, one plugged input, one 100 kΩ load. | 100/101 |
| [BMC074 negative output](../database/circuits/bmc074-negative/record.json) | [Attenuate, Offset Invert manual](https://www.bartonmusicalcircuits.com/attoffinv/Documentation.pdf), page 2, channel 1 negative output through 1 kΩ. Ideal fixed attenuation pot fully clockwise, offset pot centered, 100 kΩ load. | −(100/47) × (100/101) |
| [BMC074 positive output](../database/circuits/bmc074-positive/record.json) | Same source, channel 1 second 100 kΩ/100 kΩ inverting stage and 1 kΩ output resistor; same settings and load. | +(100/47) × (100/101) |

The BMC037 manual text and schematic agree that the TL074 follower feeds individually isolated 1 kΩ output branches. The model omits the other two outputs and other three channels; their load does not alter the declared ideal source. BMC074's centered 100 kΩ offset pot sees two 47 kΩ rail feed resistors, giving an AC Thevenin resistance of (47 kΩ + 50 kΩ)/2 = 48.5 kΩ, followed by the 100 kΩ summing resistor. The centered offset is zero for symmetric ideal rails; no nonzero offset/DC rail behavior is claimed. The independent test retains the two pot halves, both feed resistors and both loaded output stages instead of sharing the catalog's equivalent network. Names and card notes explicitly identify ideal fixed-output references.

## Reproduce

```sh
python -m unittest tests.test_source_catalog_utilities tests.test_schematic_test_bank
python scripts/build_library.py --check
make catalog-check
```

The independent reference checks 20 Hz, 1 kHz and 20 kHz without frequency warping (these are static ideal circuits), plus signed compiled Vult samples against analytical gain and ngspice. The standard catalog audit independently compares compiled impulse response against the netlist over 64 points (20 Hz–20 kHz, 48 kHz, mapped AC; limit 0.001 dB/0.01°). Each intentionally mutated resistance must disagree with the original reference even if the modified circuit agrees with its own SPICE deck. Test inputs are synthetic voltages. No physical device, finite TL074 bandwidth/slew/clipping, full pin audit, automatic image conversion, jack normalisation, control sweeps, or paired hardware capture has been qualified. The previously recorded full-module review refusals remain historical evidence.

## Results (software only)

The full catalog audit passed **29/29 automatic exports** and all five reviewed-model checks across 18 Studio entries (previously 15). Maximum gain mismatch for the three new compiled models was respectively 8.686e-9 dB, 3.303e-8 dB and 5.040e-8 dB, with zero measured phase error against the ideal reference. All three independent signed waveform and wrong-resistance controls passed. The browser executable was absent locally, so this is not a real-browser or commercial-host qualification.

## Next gates

Implement and verify explicit BMC037 jack-normalisation states, independent multichannel/fan-out loading and finite TL074 behavior, then BMC074 potentiometer positions, bipolar DC offset and headroom. Continue the existing source bank with exact revision and source-use terms before adding additional scoped entries; never treat a partial reference as a whole design.
