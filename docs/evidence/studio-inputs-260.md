# Studio input examples and explicit mic/AUX selection — checkpoint 260

Scope: user-requested Studio inputs; local-only audio, no live-device requirement. Existing circuit and export qualification remain unchanged.

- Both probe controls open Play music / Mic / AUX without requesting permission. Input inventory lists browser-exposed audio inputs only, with a system-default option. Refresh is explicit or passive on device changes; choosing an input stops old capture and never starts it. An unavailable explicit device is retained and flagged rather than silently replaced. Explicit Enable mic requests the selected exact device; monitoring stays off for every new session.
- Add bounded additive triangle and harmonic multitone probe examples with Nyquist exclusion, and five two-second local synthetic examples in Play music: sine, three tones, logarithmic sweep, impulses and seeded white noise. Route through the same performance and recording pipeline. No capture for examples. Source selection does not claim desktop loopback unless the OS exposes such a device.
- Local observed tests: 36 Studio import/control tests and 3 comparison-playback tests pass, including five new input tests (bounded synthetic data, actual performance engine in a local JS VM including loop/stop, device filtering, exact constraints, stale enumeration). Two release tests pass; Node syntax, local Markdown references and diff check pass.
- Browser suite extended for direct Mic/AUX access; no automatic capture; test-signal playback and changing example; exact auxiliary-device selection and changing a live device releases the old capture. The local Chromium launcher is unusable (binary absent), so real browser validation is pending the existing GitHub PR workflow. No physical microphone or audio-interface measurement is claimed.

No release, deploy or merge is part of this checkpoint.
