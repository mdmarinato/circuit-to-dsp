# THAT4301 RMS detector reference probe

The [manufacturer's Revision 05 model archive](https://thatcorp.com/device-models/)
provides a device macromodel, not a complete compressor circuit. This check
runs the unmodified `4301_Macro_01.lib` member of the exact archive in
ngspice; it instantiates only the RMS subcircuit. No vendor model, trace,
or audio is bundled. The script verifies both digests before simulation.

```sh
python -m scripts.check_that4301_rms_reference /path/to/THATMacroModels-Rev05.zip
python -m unittest discover -s tests -p test_that4301_rms_reference.py
```

The authored probe uses ±15 V supplies, a 2 MΩ timing resistor, 10 µF
nominal timing capacitance, and a 100 kΩ output load. A zero-mean 1 kHz
current probe steps from 100 to 10 to 1 µA **peak**, then returns to
100 µA. The experiment deliberately bypasses a product's input coupling
network so its time constants cannot obscure the detector response. We
average the output voltage over complete cycles, report each 20 dB
plateau separation and interpolate the 50% crossing of the detector's
control voltage. These times are not nominal time constants or complete
compressor gain-reduction times.

The second numerical run halves the maximum time step and checks that
voltage plateaus and crossings converge. Doubling only the timing
capacitor must change release; a zero-capacitance comparison must not
retain a long release. The doubled-capacitance plateaus need not have
fully settled in the same observation window, so they are not used for
the static scale comparison. Numerical bounds are regression gates for
this probe, not acceptance limits for a manufactured part.

The [4301 datasheet](https://www.thatcorp.com/datashts/4301data.pdf#page=10)
describes the device's log-output RMS detector and external timing
network. [Design Note 115](https://www.thatcorp.com/datashts/dn115.pdf)
also contains a VCA, a knee/ratio network and two timing modes. None of
those other blocks is validated here. This work neither converts the
archive nor qualifies DN115, hardware, Factory intake or a new release.

## Observed with the pinned model

With the refined 4 µs maximum step, the two tenfold amplitude intervals
returned 5.985 and 5.958 mV/dB, below the 6.5 mV/dB typical value quoted
for the physical detector. Nominal 10 µF gave a 75.50 ms falling
midpoint and a 0.74 ms rising midpoint. At 20 µF the falling midpoint
was 146.03 ms under the same probe (1.93×). The zero-capacitance
control crossed at the transition within one averaging period. The
largest plateau change after refinement was 0.90 µV. Keep the observed
slope distinct from the datasheet's typical value; do not infer parity
or correct the vendor model numerically to make it pass.
