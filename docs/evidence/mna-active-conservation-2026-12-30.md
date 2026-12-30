# Experimental active-current conservation and native precision floor

[Preregistered fixtures](mna-active-conservation-preregister-2026-12-30.md) · [Voltage-branch probe](experimental-mna-voltage-branch-current-2026-12-30.md) · [Roadmap](../roadmap.md)

Base: 4ae5ed102ae0c786370281443e8fe5046c80af84.

The six predeclared authored networks retain the existing fixed
48 kHz per-probe voltage/current and strict native waveform
criteria. Record direct SPICE V/E branch currents, independently
compiled node/capacitor/current traces, and all non-ground KCL
relations (including the input node via VIN). Check the voltage
source constraint, finite VCVS control relation, exact ideal
null-input relation against the labeled high-gain proxy, and
capacitor branch relations. The finite expanded fixtures are
linear open-loop-gain/one-pole/output-buffer models with no rails
or physical device claim.

    python -m scripts.check_mna_active_conservation

| Fixture | JS probes | Native probes | Reference/JS/native conservation | Full status |
| --- | ---: | ---: | --- | --- |
| Ideal Sallen-Key | 7/7 | 7/7 | pass/pass/pass | passed |
| Ideal reversed | 7/7 | 7/7 | pass/pass/pass | passed |
| Finite follower | 9/9 | 7/9 | pass/pass/fail | incomplete |
| Finite inverting | 10/10 | 8/10 | pass/pass/fail | incomplete |
| Finite follower holdout | 9/9 | 7/9 | pass/pass/pass | incomplete |
| Finite inverting holdout | not evaluated | not evaluated | not evaluated | blocked (algebraic condition guard) |

Overall 2/6 fully qualify, 42/42 measured JS probes and 36/42
measured native probes qualify individually, 5/5 measured
reference/JS conservation, 3/5 measured native conservation.
The remaining holdout is explicitly blocked rather than excluded.
The native failures in the three measured finite fixtures are
the raw internal controlled-source voltage and its Eraw
output current. A passing conservation report cannot override
a failed native waveform criterion.

## Representability is not arithmetic precision

For a fixed JS reference sample, the nearest binary32 value
gives a lower bound for the absolute deviation of any output
restricted to binary32. This is a diagnostic lower bound, not
a new tolerance or an invitation to rescale physical units.
The finite follower raw node has a maximum floor of 7.855e-7 V,
and the inverting raw node has a floor of 1.536e-6 V, both
above the fixed 1e-7 V waveform bound. The inverting Eraw
current has a floor of 1.505e-9 A/V above the 1e-9 A/V bound.
For these exact waveforms the existing binary32 output contract
cannot pass. Other individual failures have representable
targets, so arithmetic realization remains a separate issue.

    python -m unittest discover -s tests -p test_mna_active_conservation.py -v

Four tests verify ideal/input conservation, distinguish coherent
reference/JS from native refusal, and reject branch-current sign
mutations and incorrect control gain. No new profile or relaxed
unit/limit is proposed. Next, investigate the blocked algebraic
conditioning case through a separate equilibrated solve with
residual/conditioning evidence and prospective controls, not
by raising the condition bound. Hardware, DAW and Studio
behavior are not measured.
