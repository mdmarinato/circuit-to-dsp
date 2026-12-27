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

## Separate VCA polarity and temperature probe

The same archive supplies the VCA as a distinct subcircuit. This second
probe holds its output at virtual ground, tracks EC+ on SYM, and measures
a signed current slope with symmetric −10/0/+10 µA and −25/0/+25 µA
inputs. Differencing the endpoints removes bias from the reported gain.
The independent reference is the two-junction thermal law
`20 log10(e) × (EC+ − EC−) / (2 kT/q)`; it does not execute or fit the
vendor model.

```sh
python -m scripts.check_that4301_vca_reference /path/to/THATMacroModels-Rev05.zip
python -m unittest discover -s tests -p 'test_that4301*reference.py'
```

At 55 °C in ngspice, +65 mV on EC− reduced gain by 9.967 dB.
Moving the same voltage to EC+ instead raised gain by 9.969 dB,
a 19.935 dB change due solely to exchanging the control ports. Equal
voltage on both ports changed the zero-differential result by less than
0.001 dB. The observed control scale was 6.521 mV/dB with the simulator
at 55 °C and 5.965 mV/dB at 27 °C. The datasheet's nominal 6.5 mV/dB is
specified with an approximately 55 °C chip temperature; simulator
temperature is not a physical thermal model. No parameter was fitted to
force agreement. This probe does not connect the VCA to the RMS output
or claim a complete compressor result.

### Same simulator temperature does not qualify both blocks

```sh
python -m scripts.check_that4301_rms_reference /path/to/THATMacroModels-Rev05.zip --compare-temperature
```

Changing only the simulation temperature to 55 °C did **not** explain
the RMS detector's lower scale in this setup. Its measured steps
collapsed to 0.104 and 0.0011 mV/dB, respectively, under the same
current probe and termination. Halving the timestep at that temperature
changed the largest plateau by less than 7 nV. The report explicitly
marks that temperature's scale check as failed. This is a discrepancy
under this authored input and bias configuration, not proof of a
physical defect or of behavior under the manufacturer's AC test circuit.
The [gain and detector conditions](https://www.thatcorp.com/datashts/4301data.pdf#page=2)
must be matched separately. Do not qualify a shared-temperature
RMS–VCA assembly from these two component probes alone.

### AC-coupled follow-up: the simulator's operating point matters

A follow-up used the detector input coupling shown in
[Figure 2](https://www.thatcorp.com/datashts/4301data.pdf#page=4): a 47 µF
coupling capacitor, 10 kΩ input resistor, 2 MΩ timing resistor and
10 µF timing capacitor. The two independent branches received 1.0 and
0.1 V peak at 1 kHz. A series zero-volt probe measured the actual input
current. Each run allowed 4 s for charging and checked the late output
against an earlier 50 ms averaging window.

```sh
python -m scripts.check_that4301_rms_input_bias /path/to/THATMacroModels-Rev05.zip
python -m scripts.check_that4301_rms_input_bias /path/to/THATMacroModels-Rev05.zip --isolate-nodeset
python -m unittest discover -s tests -p 'test_that4301*.py'
```

At 27 °C the unhinted run showed 5.984 mV/dB and a late peak input-pin
magnitude below 18 mV. At 55 °C the unhinted model retained the intended
input-current ratio but settled with the input near −15.5 V and the
detector scale collapsed to 0.0972 mV/dB. Halving the maximum step from
15 to 7.5 µs retained this result. An ngspice `.nodeset` hint at the
RMS input, with or without a timing-capacitor hint, instead selected a
near-ground solution and restored approximately 6.54 mV/dB. A
timing-capacitor-only hint did not restore it. These hints steer the
numerical initialization; they add no physical bias component and do
not identify which operating point a real device would select.

Checking the control-output scale alone is insufficient. The receipt
separately records the actual current ratio, input voltage, settled
output and scale. The unhinted 55 °C case remains a failed control,
not a pass rescued by a preset. This is evidence about the original
macromodel under this test, not whole-compressor validation.
