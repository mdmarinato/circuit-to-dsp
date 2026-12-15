'use strict';

// Software invariants of the compiled 48 kHz instrument. No hardware recordings.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const code = fs.readFileSync(path.join(__dirname, '../web/live-kernels.js'), 'utf8');
const engine = vm.runInNewContext(code + '\nliveKernels');
const init = () => engine.Monotron_delay_instrument_init();

function sample(state, input, gate, cutoff, time, feedback, probe) {
  const value = engine.Monotron_delay_instrument(
    state, input, 220, gate, 2, .15, 0, cutoff, time, feedback, .7, probe);
  assert.ok(Number.isFinite(value) && Math.abs(value) < 3, 'Unbounded probe ' + probe);
  return value;
}

// A muted ribbon still passes line input. Check tap startup, clamping and
// fractional sample reads on both sides of the return network.
for (const [time, arrival] of [[0, 1440], [.03001, 1440], [.18, 8640], [.5, 16320]]) {
  for (const probe of [6, 12]) {
    const state = init();
    for (let i = 0; i <= arrival; ++i) {
      const x = sample(state, i === 0 ? 1 : 0, 0, 1800, time, 0, probe);
      if (i < arrival) assert.ok(x === 0, 'Echo arrived too early');
      else assert.ok(Math.abs(x) > 1e-10, 'Missing return');
    }
    const previous = state.tapTime;
    const target = time > .1 ? .03 : .34;
    sample(state, 0, 0, 1800, target, 0, probe);
    assert.ok(Math.abs(state.tapTime - previous) < .001);
    assert.ok(Math.abs(state.tapTime - target) < Math.abs(previous - target));
  }
}

for (const cutoff of [20, 100, 440, 1800, 5000, 10000, 20000]) {
  const state = init();
  const peaks = Array(13).fill(0);
  for (let i = 0; i < 96000; ++i) {
    const probe = i % peaks.length;
    const x = sample(state, 0, Number(i < 20000), cutoff, .18, .45, probe);
    peaks[probe] = Math.max(peaks[probe], Math.abs(x));
    if (i > 88000 && probe === 0) assert.ok(Math.abs(x) < .01, 'Default feedback did not decay');
  }
  assert.ok(peaks.every(x => x > 1e-6), 'Inactive instrument probe');
}

// Several ring wraparounds under full line drive, time sweeps and high feedback.
const state = init();
for (let i = 0; i < 96000; ++i) {
  sample(state, Math.sin(i / 10), 1, i % 4096 < 2048 ? 20 : 20000,
    i % 16000 < 8000 ? .03 : .34, .97, i % 13);
}
console.log('Monotron passed delay, release and stability checks on 13 probes.');
