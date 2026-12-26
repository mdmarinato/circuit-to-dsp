# Floating asymmetric diode branch

This is an owned static electrical test of the existing flat-netlist Vult
export, not a hardware capture or an external compressor/synthesizer.
A silicon model and a Schottky model face opposite directions between
two driven resistive dividers. Neither terminal is ground. Reversing
one diode, grounding the branch, or omitting the output load must be
detectable independently.

On 37 DC inputs from -0.9 to +0.9 V, the compiled product's maximum OUT
error was 0.694 µV against native ngspice and 0.061 nV against a separately
derived two-Thevenin-port equation. Reversing the test order and reordering the
component cards left the results unchanged. The wrong-polarity, grounded-branch
and omitted-load controls differed by 0.193, 0.220 and 0.627 V, respectively.

The ngspice currents closed Kirchhoff's current law to 87 fA at both
nodes. Use currents measured by ngspice for this test, not currents
recomputed with the other model's physical constants. The latter check
exceeded the predetermined current bound despite the voltage match.
The analytic reference uses its own branch law and has its own KCL check.
No acceptance bounds were loosened. This case does not qualify junction
capacitance, breakdown, temperature settings or runtime performance.

```sh
npm ci
python -m unittest discover -s tests -p test_floating_mixed_diode.py
python -m scripts.check_floating_mixed_diode
```
