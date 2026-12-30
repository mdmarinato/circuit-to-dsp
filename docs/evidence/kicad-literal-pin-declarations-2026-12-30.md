# Explicit library and instance pin evidence

The generic literal KiCad reader used the reported net contacts for
a passive component but did not reconcile a present library/instance
pin declaration. Missing contacts could therefore hide an additional
declared pin.

To reproduce using actual KiCad CLI, add a third power input pin
(number 3, name PWR) to the repository's authored RC resistor symbol.
The XML generated from that schematic records passive pins 1 and 2
and power-input pin 3 in the library, all three numbered instance
pins, and an unconnected R1.PWR net. Remove only that last net from
the XML to simulate an incomplete export. The previous reader
accepted the two remaining R1 contacts as a complete resistor,
discarding the explicitly declared third pin. This is an authored
negative control, not a claim that KiCad normally omits the contact.

The ordinary literal projection now checks the declaration when
present: exactly one matching library pin block with numbered passive
pins 1 and 2 (and K/A roles for diodes), and exactly the two
numbered instance pins when their declaration exists. Older typed
XML without explicit pin declarations still uses the checked contacts.
The rheostat and ideal op-amp retain their separate three-pin
validation; the boundary profile retains its stricter stock checks.

The Studio route returns a structured inspection-only diagnosis with
the exact reference; the CLI fails before publishing output.
It does not invent a contact or remove a declared pin. The baseline
failed eleven subcases, including the actual incomplete XML control,
wrong/duplicate/extra library declarations, instance-only extra
pins, inconsistent diode pin names, CLI and both HTTP mounts.

    PYTHONPATH=tests:. python -m unittest test_kicad_literal_pin_declarations -v

Local KiCad export uses isolated XDG directories. This establishes
recognition and connectivity consistency, not device behavior or
physical equivalence.
