# Audit KiCad pin connectivity

With the [review environment](build.md) active and `kicad-cli` on PATH, run the following from the repository root. Tested with KiCad 9.0.2.

```sh
python scripts/check_kicad_pins.py
python -m unittest discover -s tests -p 'test_kicad*.py' -v
```

The [audit](../scripts/check_kicad_pins.py) exports the same bytes of each trusted `fixtures/kicad/*.kicad_sch` twice in temporary directories. Circuit2DSP reads KiCad XML. A separate reader takes numbered pins and values from KiCad’s OrCAD PCB II export. The audit compares the XML graph and each paired, checked-in vector PDF graph against those records. Both exports share KiCad’s connectivity engine. This checks extraction only, without simulation or hardware measurements.

Each component ID, model and numbered pin must match. Internal nets may change names one-to-one. IN, OUT and ground stay fixed. The audit checks native pin labels, maps diode pin 2 to the anode and amplifier pins 1–3 to output, minus and plus, and compares complete pin groups to catch splits and merges. It checks normalized literals such as `3k3` → `3.3k` exactly and SI values with relative tolerance `1e-12` and zero absolute tolerance.

Six intact XML/PDF pairs should match, including the short ground wire in `high_pass_short`. The two diode drawings have XML checks only. Both readers must reject the joined L1 pins. The swapped follower must retain its actual XML pins and fail the negative feedback check. Its PDF must fail at the inverting input check. An unexpected result exits nonzero.

Only the simple OrCAD records and value formats in these fixtures are covered. The [regressions](../tests/test_kicad_pins.py) exercise altered pins and values without KiCad. The live fixture test skips if the executable is missing.

Replotting `high_pass_short` exposed an ambiguity for labels centered on short leads. The vector reader can now resolve a tie only for two endpoints of one wire and an upright KiCad label whose origin matches a unique endpoint within 0.15 PDF points. A separate [regression](../tests/test_kicad_fixture.py) plots three variants and checks that detaching the ground label by 0.25 mm blocks import.

## Signal ports with different labels

KiCad XML designs with unambiguous **IN**, **OUT**, and **GND** still open
directly. For other names, Studio can ask for the exact input, output
and return nets after checking the symbols and contacts. Choose three
distinct nets, then select **Apply ports**. Picking values alone does
not send another request or replace the active circuit.

The picker does not infer a connector's purpose or join ground domains.
Recognizable power-rail labels are excluded; any unassigned open
contact, unsupported device or invalid circuit remains blocked. The
choice binds to the original XML bytes, and the recognized-graph
download records the original net names and source digest. The
ordinary Vult export uses the normalized circuit with those roles.
No KiCad executable runs when XML is uploaded.

## Passive SPICE exports

On a trusted local design, run
`kicad-cli sch export netlist --format spice -o filter.cir filter.kicad_sch`.
For a supported passive R/C/L circuit, open the resulting `.cir`
directly in Studio. No intermediate rename or netlist rewrite is needed
for the standard signal nets `/IN`, `/OUT`, and `GND`.

Studio recognizes a narrow KiCad-style grammar: the title, literal
four-field R/C/L rows, optional full-line comments, and a terminal
`.end`. It does not run the uploaded file, identify the program that
created it, or process other directives, sources, or device models.
Use KiCad XML if ports need explicit selection or the SPICE export has
opaque device lines. Those XML cases still require a supported DSP model.

**Component sources** lists the original line, value token and numbered
net names, including opaque KiCad names like `Net-_L1-Pad1_`. The graph
download records the SHA-256 of the original bytes, not a hash of its
normalized netlist. SPICE scale factors are unchanged: use `Meg` for
mega and bare `M` or `m` for milli. This KiCad-style reader also accepts
bounded scientific literals such as `1e-7` and `1.0E+4`, without changing
the original value tokens in the audit. It normalizes only the projected
netlist; suffixes combined with exponents and expressions are refused.
This is notation support, not support for additional device models.

## One strapped potentiometer in an RC ladder

Export a single-sheet KiCad XML netlist with **IN**, **OUT**, and **GND**
labels. Use a stock `Device:R_Potentiometer` with a literal total
resistance (1 Ω to 10 MΩ) and connect pin 2 directly to either pin 1
or pin 3. Keep the two end nets distinct. In the supported two-stage RC
ladder, that two-terminal resistance can be in a series leg or the
output load. A three-net divider, a floating wiper, shorted ends,
ambiguous library pins or a conflicting simulation model does not export.

Open the XML with **Convert circuit**. **Component sources** lists the
original KiCad reference, all numbered contacts and the end to which the
wiper is strapped. The **VR1** control for **RV1** ranges from 1% to 100%
of total electrical resistance. It is not knob angle or measured taper;
the direction of the physical knob depends on the wired end. **Download
Vult** captures the selected value. The existing circuit remains loaded
if a new XML cannot supply a supported DSP model.

The original [series](../fixtures/kicad/rc_ladder_rheostat_series.kicad_sch)
and [load](../fixtures/kicad/rc_ladder_rheostat_load.kicad_sch) designs use
unchanged Device symbols from KiCad 10.0.8 under its
[library license and design exception](https://www.kicad.org/libraries/license/index.html).
Their corresponding XML and the divider and open-wiper controls are in
the same directory. No symbol library is redistributed separately.

`python scripts/check_kicad_pins.py` compares numbered contacts with
OrCAD. `python scripts/check_rheostat_browser.py` imports through Studio,
downloads the 1%, 50%, and 100% Vult variants, compiles their actual
`process()` entries and compares them against separate ngspice AC decks.
These checks do not measure a physical potentiometer.

## Passive value notation

The XML importer distinguishes KiCad engineering labels from raw SPICE.
In KiCad, `1M` and `1MΩ` are one megohm, `1m` is one milliohm, and
`2M2` is 2.2 megohms. In a plain SPICE netlist, leave the existing SPICE
meaning intact: use `1Meg` for one megohm, because bare `M` means milli.
**Component sources** preserves the original KiCad label.

Native resistor, capacitor and inductor labels may use a compatible
suffix, for example `10 kΩ`, `2µF` or `1mH`. A wrong-dimension unit is
rejected rather than silently stripped. The ambiguous bare `1F` label
is also rejected: some KiCad SPICE exports pass it through as femto.
To express one farad, use `1` as the capacitor value.

Run `python scripts/check_kicad_units.py` for official KiCad XML/SPICE
exports and measurements of the Vult downloads against ngspice. The
check includes a milliohm result against the megohm circuit as a
deliberately failing reference pair.

### Two-jack attenuator pilot

This pilot reports an explicitly supported switched TS jack pair and three
fixed resistor branches from single-sheet KiCad XML. Studio keeps the
previous circuit active during inspection and offers a JSON download of
all twelve original contacts, including the two unused switch contacts.

To simulate a load, explicitly choose the input jack and enter your receiving
device's input impedance in whole ohms (1 kΩ to 100 MΩ). The opposite
jack becomes the output. Apply these conditions to hear the modeled circuit
or download its Vult source. The model record links the selected direction,
load, source XML, netlist and Vult checksums. Change the load in the
attenuator form; resistance sliders are locked on the applied model. A
manual netlist edit starts a new circuit without the verified record. The virtual load is marked as
an application assumption, not a component found on the board. A canceled
or rejected selection leaves the current audio and export unchanged. Arbitrary
connectors and powered circuits remain unsupported.

The initial externally authored test is Len Popp's
[Attenuator](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/misc/Attenuator)
(CC BY 4.0). The repository tests use a separately authored asymmetric
topology, not a copy of the source schematic. This report does not
establish a match to physical audio.


The local browser check covers both directions at 100 kΩ and 1 MΩ, confirms
the live digital signal gain in Chromium and rejects obsolete responses.
Run `python scripts/check_attenuator_browser.py --model-output build/attenuator-check`
followed by `python scripts/check_attenuator_reference.py build/attenuator-check --case authored`
to compare the actual downloaded Vult with an independent ngspice deck.

For a private project, the same attenuator model can be built in one local
command from a KiCad schematic (with KiCad CLI installed) or native XML:

    python -m circuit2vult.circuit2vult attenuator.kicad_sch --attenuator-input J1 --output-load-ohms 100000 --out build/attenuator

Use the jack reference printed on your schematic and your receiving device's
load; the example does not supply defaults. The command writes only a measured
Vult model, normalized netlist and JSON report after validation passes. It
records the original source digest and the KiCad XML digest separately. Use
the reference option with a separately prepared text netlist to compare
topology. The local ngspice check alone validates the compiled response
of the projected circuit, not physical audio.
