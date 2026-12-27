# Loaded NPN static holdout

This authored electrical test extends the [terminal-current comparison](owned-bjt-static.md)
to a circuit with feedback through emitter degeneration. It uses the same synthetic
NPN constants without fitting, a 5 V rail, 33 kΩ base resistor, 470 Ω emitter
resistor, and separate 2.2 kΩ and 4.7 kΩ resistive collector loads. Each load uses
49 drive voltages from 0 to 2.4 V. The sweep covers near-cutoff and points with
both junctions forward biased; this test does not simulate switching in time.

Run `python -m scripts.check_loaded_bjt_dc` with libngspice available. The native
reference measures three node voltages and the two source currents, and must
return the complete declared sweep. The other implementation solves three
nonlinear node-current balances by damped Newton iteration, starting from the
unbiased stage and continuing along its own previous solutions. No native
solution initializes the independent solve.

Across 98 operating points the largest node difference was below 1.42 µV and
the largest source-current difference below 0.327 nA. The declared limits are
100 µV, 50 nA, and 50 fA independent node-current residual. Switching the
collector load in the comparison produced a peak collector error above 2.22 V;
omitting the reverse junction exceeded 1.23 V. These deliberate negative
controls distinguish circuit wiring and device law from simple sample agreement.

This is a static synthetic-stage comparison. It contains no measured component
curve, dynamic capacitance, noise, hardware or audio qualification, importer,
exported plugin, or proof of an external synthesizer or compressor.
