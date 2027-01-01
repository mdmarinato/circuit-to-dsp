# BMC101 Electret Microphone

- [Author project](https://www.bartonmusicalcircuits.com/microphone/index.html).
- [Original PDF](https://www.bartonmusicalcircuits.com/microphone/documentation.pdf),
  dated 2023-03-20, drawing on page 2, BOM on pages 3–4 and board images on page 4.
- [Receipt](../../database/source-revision-audits/bmc101-intake-889.json) and [replay](../../scripts/check_bmc101_intake.py).

The visible circuit biases an electret capsule through 33 kΩ, applies
a noninverting variable first gain and an inverting second gain with
back-to-back zeners, and provides audio, envelope and gate outputs.
The author links a [candidate microphone capsule](https://www.taydaelectronics.com/microphones/condenser-microphone-1-5k-ohm-1-5v.html).
The schematic contains two fixed 100 kΩ resistors absent from the BOM
and two fixed 10 kΩ resistors where the BOM lists one. The author
describes an approximate 5 V capsule supply from the 33 kΩ/100 kΩ
divider and a second stage gain of approximately −5; the actual loaded
bias and the literal 47 kΩ/10 kΩ ratio need distinct verification.
The BOM permits 1N4732, 1N4733 or similar zeners, so the fitted type
is not established. Offboard jack tip and sleeve roles are described,
but numbered physical contacts and trace continuity are not qualified.
Original graph and conversion refuse the image PDF (HTTP 422).
The source artwork and author sound samples are not redistributed;
no samples were fetched. No full DSP, electroacoustic capsule model
or physical fidelity is claimed.

## Literal visible contact review (CP890)

[Receipt](../../database/source-revision-audits/bmc101-visible-connectivity-890.json)
and [replay](../../scripts/check_bmc101_visible_connectivity.py) retain
103 logical terminal incidences: 16 resistors, nine capacitors, three
potentiometers, five diode/LED symbols, two capsule terminals, 14
numbered TL074 contacts, 10 Eurorack contacts, four alternate power
connector contacts and four wirepads. Gain contact 3 is explicitly
unconnected in the drawing; release contacts 1 and 2 are tied.
The visible zeners have their anodes joined; actual zener type and
capsule terminal behavior are not determined. The actual board
remap, offboard numbered jack contacts, and continuity are unqualified.
