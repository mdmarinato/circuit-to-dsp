# Prospective series RLC mixed-unit boundary study

Base: 455bd2db20d42778ec3bd0d5ee862c32b41c948e.

The previous ordered series RLC study used fifteen known cases.
Freeze five new value strata and two element orders (ten
prospective attempts) plus the existing weak-damping control.
Choose low/high resonance and damping/impedance extremes, not
after measurement. For every eligible case retain the three
mixed-unit observations and both balanced single/ordered forms,
same dyadic step/noise/zero-tail input and independent series
reference, native/JS/tail limits. The presence of a nonsettling
case is not a reason to drop it.

| Name | R | L | C |
| --- | ---: | ---: | ---: |
| moderately_underdamped | 47 | 10m | 100n |
| weakly_damped | 4.7 | 10m | 100n |
| slow_loaded | 3.3k | 1 | 1u |
| ultrasonic | 1k | 100u | 1n |
| near_nyquist | 150 | 1m | 47n |

Orders RLC and LCR for each; separate original weak-damping
control RLC. The original independent pole/coefficients guard
is still mandatory; an exact guard refusal in a prospective
case is reported as original_guarded and not a candidate pass.
Other failures remain blocked/incomplete. No profile, CLI or
physical gate change.
