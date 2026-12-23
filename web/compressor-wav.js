/* Local WAV processing for the explicitly supported generated dynamics profiles. */
(function (root) {
  'use strict';
  const rate = 48000;
  const maxFrames = 30 * rate;
  const maxBytes = 2 * maxFrames + 65536;

  function makeProcessor(model) {
    const coefficient = ms => -Math.expm1(-1 / (rate * (ms / 1000)));
    if (model.kind === 'generated_leveler') {
      const {fast_ms, slow_ms, fast_weight, slow_weight} = model;
      // Mirror the recognizer's numeric limits. Allow only multiplication
      // roundoff at the 3x boundary when converting seconds to milliseconds.
      if (![fast_ms, slow_ms, fast_weight, slow_weight].every(Number.isFinite) ||
          fast_ms < 2 || fast_ms > 250 || slow_ms < 3 * fast_ms * (1 - 2 * Number.EPSILON) ||
          slow_ms > 5000 || fast_weight < .05 || fast_weight > 5 ||
          slow_weight < .05 || slow_weight > 5)
        throw Error('The generated leveler parameters are unavailable.');
      const a = coefficient(fast_ms), b = coefficient(slow_ms);
      let fast = 0, slow = 0;
      return pcm => {
        const mag = Math.abs(pcm / 32768);
        const y = pcm * Math.exp(-fast_weight * fast - slow_weight * slow);
        fast += a * (mag - fast);
        slow += b * (mag - slow);
        return y;
      };
    }
    if (model.kind !== 'generated_compressor')
      throw Error('This circuit does not support local WAV processing.');
    const {attack_ms, release_ms, threshold_volts, reduction_exponent} = model;
    if (![attack_ms, release_ms, threshold_volts, reduction_exponent].every(Number.isFinite) ||
        attack_ms <= 0 || release_ms <= 0 || threshold_volts <= 0 ||
        reduction_exponent <= 0 || reduction_exponent >= 1)
      throw Error('The generated compressor parameters are unavailable.');
    const attack = coefficient(attack_ms), release = coefficient(release_ms);
    let env = 0;
    return pcm => {
      const gain = env <= threshold_volts ? 1 : (env / threshold_volts) ** -reduction_exponent;
      const mag = Math.abs(pcm / 32768);
      env += (mag > env ? attack : release) * (mag - env);
      return pcm * gain;
    };
  }

  function render(input, model) {
    if (input.byteLength < 44 || input.byteLength > maxBytes)
      throw Error('Choose a PCM16 WAV up to 30 seconds.');
    const view = new DataView(input);
    const id = (offset, name) => Array.from(name).every((ch, i) => view.getUint8(offset + i) === ch.charCodeAt(0));
    const fail = () => { throw Error('Choose an intact mono PCM16 WAV at 48 kHz.'); };
    if (!id(0, 'RIFF') || !id(8, 'WAVE') || view.getUint32(4, true) !== input.byteLength - 8) fail();
    let format = false, data = 0, size = 0, chunks = 0;
    for (let start = 12; start < input.byteLength;) {
      if (++chunks > 256 || input.byteLength - start < 8) fail();
      const length = view.getUint32(start + 4, true);
      const value = start + 8, next = value + length + (length % 2);
      if (next > input.byteLength) fail();
      if (id(start, 'fmt ')) {
        if (format || !(length === 16 || (length === 18 && view.getUint16(value + 16, true) === 0)) ||
            view.getUint16(value, true) !== 1 || view.getUint16(value + 2, true) !== 1 ||
            view.getUint32(value + 4, true) !== rate || view.getUint32(value + 8, true) !== rate * 2 ||
            view.getUint16(value + 12, true) !== 2 || view.getUint16(value + 14, true) !== 16) fail();
        format = true;
      } else if (id(start, 'data')) {
        if (!format || data || !length || length % 2) fail();
        if (length / 2 > maxFrames) throw Error('Choose a WAV up to 30 seconds.');
        data = value;
        size = length;
      }
      start = next;
    }
    if (!data) fail();
    const next = makeProcessor(model);
    const out = new Uint8Array(44 + size);
    out.set(new TextEncoder().encode('RIFF'), 0);
    out.set(new TextEncoder().encode('WAVEfmt '), 8);
    out.set(new TextEncoder().encode('data'), 36);
    const dest = new DataView(out.buffer);
    dest.setUint32(4, 36 + size, true);
    dest.setUint32(16, 16, true);
    dest.setUint16(20, 1, true);
    dest.setUint16(22, 1, true);
    dest.setUint32(24, rate, true);
    dest.setUint32(28, rate * 2, true);
    dest.setUint16(32, 2, true);
    dest.setUint16(34, 16, true);
    dest.setUint32(40, size, true);
    for (let i = 0; i < size; i += 2)
      dest.setInt16(44 + i, Math.round(next(view.getInt16(data + i, true))), true);
    return {wet: out, duration: size / (2 * rate)};
  }

  const api = {maxBytes, render};
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.generatedDynamicsWav = api;
})(globalThis);
