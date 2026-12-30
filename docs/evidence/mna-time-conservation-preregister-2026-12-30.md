# Preregistered discrete-time conservation for ordered passive MNA

Frozen after checkpoint 54. Use three representative RC cases
(grounded, reversed floating, reversed mixed) from the six authored
RC cases and three known series RLC cases (reference RLC,
higher-frequency LCR, loaded CRL). Use original 4096-sample
dyadic step/noise/zero-tail stimulus at 48 kHz. No new product
scope or change of output units. The reference is the unreduced
full MNA trapezoidal solve; actual ordered scalar JS/native
each render every non-ground internal node, capacitor drop,
inductor current where present, and VIN current.

Independently reconstruct the discrete-time graph constraints:
for each capacitor, paired current is 2Fs*C*(v[n]-v[n-1]);
for each resistor, paired current is (v[n]+v[n-1])/R;
for voltage-defined and inductor branches, paired current is
i[n]+i[n-1]. Check every non-ground node including IN with
oriented incidence. For capacitors also check measured drop
against node difference; for inductors check paired voltage
against 2Fs*L*(i[n]-i[n-1]). The prior state is zero.
Reference S is the sum of magnitudes of participating terms,
reference absolute/relative gate 2e-10+1e-7*S for current,
2e-8+1e-7*S for voltage. JS component error budgets use
existing reference tolerances, native budget adds existing
scalar waveform limits. Candidate residual <= reference
residual plus propagated per-component error budget.
Individual waveform qualifications and terminal limits remain
mandatory. This establishes discrete numerical coherence, not
physical conservation or a replacement for independent ngspice
frequency comparisons. Negative controls reverse an entire
branch current or capacitor orientation in the measured vectors
without changing the graph.
