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
