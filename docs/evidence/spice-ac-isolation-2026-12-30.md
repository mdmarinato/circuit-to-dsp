# Isolated ngspice AC references

A follow-up to the implicit CSHUNT import finding reproduced
reference-state contamination inside the independent AC helper:
a plain RC deck had magnitude 0.9980319045 at 1 kHz, an authored
variant with CSHUNT=1u had magnitude 0.1556584103, and the next
plain deck unexpectedly retained 0.1556584103. Setting CSHUNT
to zero did not clear the inherited state in this installed
ngspice library; resetting the circuit was not sufficient.
This is a measurement-integrity issue, not an altered DSP
coefficient or broadened importer.

Each AC reference deck now runs in a new short-lived internal
ngspice worker process. The parent continues to generate the
same reference deck and selected probe identities, including
finite amplifier models and explicit branch currents. The worker
preserves explicit 16-digit output precision and the same frequency
and pointwise comparison limits. It reports only the measured
complex vectors, and the parent requires the exact shape and
finite values. Missing or malformed worker output refuses.
The worker is an internal reference helper, not an uploaded
raw SPICE execution profile; the typed importer still refuses
unsupported topology-altering options.

The regression recreates the authored plain/implicit/plain
experiment and then a separate ordinary call. Both plain
references now match the independent RC response at the
original precision, and the authored implicit case still
measures its expected different response.

    python -m unittest discover -s tests -p test_spice_ac_isolation.py -v
    python -m unittest discover -s tests -p test_spice_ac_precision.py -v
    python -m unittest discover -s tests -p test_spice_capacitance_option.py -v

The transient-specific reference helpers are unchanged by
this AC isolation checkpoint. No model provider, sample rate,
topology scope, generated source default or limit changes.
