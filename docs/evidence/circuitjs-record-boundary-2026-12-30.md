# Shared CircuitJS record boundary

Plain passive text had already rejected invisible separators, but
typed CircuitJS intake could catch that rejection and fall through to
the catalog oscillator recognizer. Its Python splitlines accepted
vertical tab, form feed, file separator, NEL, Unicode line and
paragraph separators as if they were ordinary records.

Using the existing qualified relaxation oscillator fixture, replacing
only its first newline with U+000B or U+2028 still returned the
original 40.58679289839542 Hz ideal estimate from the oscillator
recognizer. Re-encoding this modified text as a .ctz also returned
a generated oscillator from the actual typed Studio HTTP route.
The passive rejection had therefore not protected the fallback.
This is an internal character-boundary discrepancy, not a claim
about every CircuitJS simulator's file loader.

Record validation is now shared at the decoded source boundary,
before any profile can run. The direct passive and oscillator
recognizers also use the same boundary. CRLF and CR remain legitimate
record endings, and the decoder returns the original text, not a
normalized copy, so existing decoded/source hash evidence stays exact.

The expanded regression initially failed fourteen subcases
(oscillator recognition, typed dispatch and all four HTTP
mount/encoding combinations). The direct passive regression is
also covered. The actual typed routes now refuse without publishing
a generated oscillator or Vult.

    PYTHONPATH=tests:. python -m unittest test_circuitjs_record_boundaries -v

No oscillator model, nominal settings, audio synthesis, or physical
measurement claim has changed.
