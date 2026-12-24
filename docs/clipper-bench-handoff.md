# Local clipper bench handoff

Use this checklist with the [measurement guide](factory-measurement.md).
It is for an authorized, isolated, low-voltage signal-level setup only.
Do not connect mains, power outputs or unknown ground references. Confirm
the instrument input range and grounding arrangement before connecting probes.

1. Document the as-built revision, diode identity/orientation, R and C,
   source impedance, effective output load (including the probe), common
   return and the exact Vin/Vout measurement nodes. Log the actual stimulus
   amplitude, frequency and offset, source/load settings and temperature if
   known; do not substitute generator settings for terminal Vin.
2. Use two simultaneously sampled DC-coupled channels on the same clock.
   Verify polarity, gain, offset, skew and adequate headroom via loopback
   using the final ranges, leads and acquisition settings. Record calibration
   and uncertainty. Reject captures with overload, missing samples or
   unaccounted channel delay. Never use automatic gain or offline alignment.
3. Before held-out capture, freeze the model, fit captures (if any), expected
   time-grid tolerance in seconds and maximum voltage error in volts; put
   uncertainties in the same units. Keep distinct files and IDs for any fit
   group and the held-out group, and preserve actual capture conditions in
   the receipt. Do not score a fit capture as held out.
4. From the same acquisition, save two distinct SI CSVs:
   `time_s,vin_v` and `time_s,vout_v`. Preserve the timestamps and sampled
   numeric precision. Apply only the declared calibration. Drive the frozen
   local model with the measured Vin and write `time_s,vout_pred_v` on the
   exact same grid. Do not pad, resample or infer gains and offsets.
5. From the checkout run
   `python scripts/compare_physical_voltage.py path/to/receipt.json HELD-OUT path/to/prediction.csv`.
   Save the report and hashes alongside the local files, not in Git. A
   numeric match is conditional on the declared setup; independently verify
   the setup/provenance before claiming any hardware validation.

For a reproducible software-only handoff check, run
`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests:. python -m unittest test_compare_physical_voltage.VoltageComparisonTests.test_cli_synthetic_handoff -v`.
This runs the same CLI on a temporary, **synthetic parser fixture**, never
a bench record. The one held-out fixture has 0.01 V uncertainty and a
0.05 V limit; its three local predictions exercise `matched`,
`indeterminate`, and `outside`, respectively. No hardware is verified.
