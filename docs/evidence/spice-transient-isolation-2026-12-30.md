# Isolated ngspice transient and DC references

The AC isolation follow-up reproduced the same inheritable
CSHUNT contamination in the transient helper. On an authored
zero-start reactive RC step, the original plain reference
reached 0.125 V at sample 32. The implicit-capacitance variant
reached approximately 0.036058 V, and the next plain trace
incorrectly retained the latter result; the maximum discrepancy
from the first reference was approximately 0.117906 V.

The transient/DC probe helper now builds the same PWL deck and
explicit model and solver settings, but runs each full reference
in a fresh ngspice worker. The worker keeps the existing DC sweep
and transient within that one circuit, including the original
zero-input/reactive constraint, sample-rate/step, per-vector
wrdata precision, and interpolation and stimulus checks.
The parent validates exact node-key sets, DC sweep length/values
and finite waveform dimensions from the worker. A missing,
failed or malformed worker refuses rather than returning a
partial trace. The public Python return structure is unchanged.

A second ordinary trace after the authored CSHUNT variant now
matches the first ordinary trace sample-for-sample. This fixes
reference contamination without changing any DSP approximation,
generated source, supported input or product comparison limits.
The typed input parser still refuses implicit CSHUNT.

    python -m unittest discover -s tests -p test_spice_transient_isolation.py -v
    python -m unittest discover -s tests -p test_diodes.py -v
    python -m unittest discover -s tests -p test_transient_reference.py -v
    python -m unittest discover -s tests -p test_coupled.py -v
    python -m unittest discover -s tests -p test_compressor_v2_bias.py -v
    python -m unittest discover -s tests -p test_automatic.py -v

The full older AC and transient reference targets use the same
independent ngspice library; this is process-state isolation,
not use of a different simulator or evidence of hardware fidelity.
