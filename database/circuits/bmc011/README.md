# BMC011 Wave Animator

The Barton master list names this module **BMC011 — WAVE ANIMATOR** under *Analog projects*. The module page uses **BMC11 Waveform Animator**. Three LFOs modulate one audio input, and the circuit sums the three cells into one output. [Master list](https://www.bartonmusicalcircuits.com/synthstuff.html#master) · [Analog category](https://www.bartonmusicalcircuits.com/synthstuff.html#analog) · [Module page](https://www.bartonmusicalcircuits.com/saw/index.html)

## Source material

- The original board photo and schematic support board and circuit inspection. [Board photo](https://www.bartonmusicalcircuits.com/saw/pic.jpg) · [Manual and schematic](https://www.bartonmusicalcircuits.com/saw/documentation.pdf)
- The manufacturer's recordings vary the controls and input frequency during playback. [Sawtooth](https://www.bartonmusicalcircuits.com/mp3s/waveansaw.wav) · [Triangle](https://www.bartonmusicalcircuits.com/mp3s/waveantri.mp3) · [Sine](https://www.bartonmusicalcircuits.com/mp3s/waveansin.mp3)
- The nominal model uses three cells and a ±12 V supply. [Pin-level netlist](../../../fixtures/barton/bmc011-pins.cir) · [Vult model](../../../web/references/bmc011_wave_animator.vult) · [Catalog record and checksums](record.json)

<a name="auditoria-pino-a-pino"></a>

## Pin-level audit

When the uploaded PDF matches the April 8, 2013 Barton manual byte for byte, the Studio recognizes its SHA-256 and returns the audited SPICE netlist, Vult code and four seconds of WAV audio from the compiled code. This path uses the verified pin mapping for the known PDF. Compatible scans follow the workflow below.

| Component | PDF evidence |
| --- | --- |
| TL072, page 3 | Pins 1–3 are the inverted output `negin`, the inverting node with 100 kΩ from IN and 47 kΩ of feedback, and GND. Pins 5–7 are GND, the three-cell sum with 220 kΩ of feedback, and the output before the 1 kΩ resistor. |
| TL074, page 3, one per cell | Pins 1–3 are comparator output, triangle and IN. Pins 5–7 are GND, local summing node and mixer output. Pins 8–10 are triangle, integrator node and GND. Pins 12–14 are Schmitt threshold, GND and Schmitt output. |
| Cell, pages 3 and 5 | The comparator output feeds the 120 kΩ resistor and the 1N4148 anode. The cathode, triangle, inverted signal, −12 V offset and feedback reach the local summing node. Each output passes through 330 kΩ before the final sum. The integrator uses a 100 nF capacitor. Terminals 1 and 2 of the 1 MΩ pot are tied together in the 10 kΩ/220 Ω divider. |
| Power, pages 4 and 5 | TL072 pins 8 and 4 are positive and negative. TL074 pins 4 and 11 are positive and negative. J1 pin 1 is positive, pins 2–3 are GND and pin 4 is negative. X1 pins 9–10 are positive, pins 3–8 are GND and pins 1–2 are negative. R32 and R33 are 10 Ω, with two 10 µF capacitors and eight 10 nF capacitors. |

The SPICE export includes a test stimulus and load. The WAV uses the behavioral Vult model with three nominal positions defined by resistance. Validation against a matched hardware recording is pending.

Run the automated Chromium upload check from the repository root:

```sh
BMC011_PDF=/path/to/documentation.pdf python scripts/check_studio.py
```

## Scan conversion

Upload the full third page in color as a single-page PDF, PNG or JPEG. The reader locates the six amplifier symbols, distinguishes their positive and negative inputs and follows the colored segments and junctions. The conversion profile verifies the nominal labels and compares measured component connections with the audited netlist. A matching graph enables the Vult export. The other manual pages supply the power pins and the three copies of the cell. The compiled Vult model generates four seconds of WAV audio with a 110 Hz sine wave at 3 V peak.

| Validation | Result |
| --- | --- |
| Six amplifier symbols | All 18 terminals found across 12 localization variants at 72 and 96 DPI |
| Nominal color conversion | 18 of 18 PNG, JPEG and rasterized PDF cases at 72 and 96 DPI, rotated −1°, 0° and +1° |
| Rejection cases | An open pin, short, missing polarity mark or missing value sends the scan to review |
| Simulated behavior | 0.0044 V RMS mixer error and less than 0.04% difference in all three LFO frequencies |
| Matched hardware audio | Pending. The manufacturer's demos support timbre comparisons. |

The catalog lists this module as a test reference. This profile covers the geometry of the audited revision. Board photos, alternate layouts and full grayscale recognition require separate validation.

```sh
python scripts/check_bmc011_scan_conversion.py documentation.pdf --studio-fixture /tmp/bmc011-scan.pdf
BMC011_PDF=documentation.pdf BMC011_SCAN_PDF=/tmp/bmc011-scan.pdf python scripts/check_studio.py
python scripts/check_bmc011.py --audio-dir database/circuits/bmc011/local
```
