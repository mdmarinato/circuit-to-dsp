# Preregistered active-current conservation study

Base: 4ae5ed102ae0c786370281443e8fe5046c80af84.

Freeze six authored independent two-storage networks before measuring:
unity-gain ideal Sallen-Key nominal and reversed passives, finite
VCVS follower with 10 kohm load, finite inverting with 10 kohm
load, and two prospective different gain/GBW/resistor/capacitor/load
combinations. The exact values and topology are in
scripts/check_mna_active_conservation.py. Do not export a new
product profile. The ideal O reference is the existing finite
1e9-gain E proxy, separately labeled. Finite VCVS references use
explicit controlled sources and one RC pole, not hardware models.

Reuse the existing seven frequencies bilinear-mapped at 48 kHz,
8192 unit impulse samples, strict current A/V and voltage V/V
absolute/relative thresholds, native waveform tolerance (1e-9 A/V
or 1e-7 V), and tail criteria. Directly measure all V/E branch
currents, compare every node/capacitor/current compiled probe, and
retain each result. For ideal O, measure the named E proxy current.
Report the closest possible binary32 rounding floor for the
actual JS waveform independently of observed arithmetic error.
It is not a relaxation of the native gate.

Check all non-ground KCL nodes, now including the unit-input node
because VIN current is directly probed. Derive resistor and
capacitor currents from graph values and independently measured
oriented capacitor voltages. Voltage-defined branches use the
direct current probe. Constitutive relations check capacitor drop,
independent unit voltage, controlled E output minus gain times
control voltage, and ideal O null differential voltage (finite
proxy checked against existing absolute/relative voltage limits).
Reference bounds are the existing KCL and branch criterion;
propagate the corresponding per-probe point bounds for JS/native,
adding the observed reference residual. Point, waveform and
conservation outcomes are separate; a coherent native result
cannot override an individual strict waveform failure.

    python -m scripts.check_mna_active_conservation
