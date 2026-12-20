'use strict';

// Check the four ideal voltage selectors in the compiled Studio kernel.
const assert = require('node:assert/strict');
require('../web/live-kernels.js');

for (const a of [-2, 0, 3]) for (const b of [-1, 0, 4]) for (const c of [-3, 0, 2]) {
  const hi = Math.max(a, b, c), lo = Math.min(a, b, c);
  [hi, -hi, lo, -lo].forEach((expected, output) => {
    const actual = liveKernels.Cgs26_logic(a, b, c, output);
    assert(actual === expected, `CGS26(${a}, ${b}, ${c}) output ${output} expected ${expected}, got ${actual}`);
  });
}
console.log('Checked four CGS26 outputs for 27 input combinations.');
