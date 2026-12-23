/* Local WAV processing for the explicitly supported generated dynamics profiles. */
(function (root) {
  'use strict';
  const secondsLimit = 30;
  const baseRate = 48000;
  const highRate = 96000;
  const dynamicsRates = [44100, baseRate, highRate];
  const usesNativeRates = model => ['generated_compressor','generated_leveler'].includes(model.kind);
  const maxBytesFor = model => 4 * secondsLimit * (usesNativeRates(model) ? highRate : baseRate) + 65536;

  function driveProcessor(model) {
    const {resistance_ohms:r, isat_amperes:is, emission_coefficient:n, temperature_c, processing} = model;
    if (![r,is,n].every(Number.isFinite) || r < 10 || r > 1e6 ||
        is < 1e-14 || is > 1e-5 || n < 1 || n > 3 ||
        temperature_c !== 27 || processing !== 'first_order_adaa')
      throw Error('The generated diode drive parameters are unavailable.');
    const scale = 2 * r * is, thermal = n * (8.617333262145e-5 * 300.15);
    function transfer(x) {
      const mag = Math.abs(x);
      let lo = 0, hi = mag;
      for (let i = 0; i < 45; i++) {
        const v = (lo + hi) * .5;
        if (v + scale * Math.sinh(v / thermal) < mag) lo = v;
        else hi = v;
      }
      return (x < 0 ? -1 : 1) * (lo + hi) * .5;
    }
    let previous = 0, area = 0, primed = false;
    return x => {
      const v = transfer(x), a = v / thermal, half = Math.sinh(.5 * a);
      const integral = .5 * v * v + scale * (v * Math.sinh(a) - 2 * thermal * half * half);
      const delta = x - previous;
      const y = !primed ? v : Math.abs(delta) < 1e-3 ?
        transfer(.5 * (x + previous)) : (integral - area) / delta;
      previous = x;
      area = integral;
      primed = true;
      return y;
    };
  }

  function makeProcessor(model, rate) {
    if (model.kind === 'generated_drive') {
      const next = driveProcessor(model);
      return pcm => 32768 * next(pcm / 32768);
    }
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

  function startRender(input, model) {
    if (input.byteLength < 44 || input.byteLength > maxBytesFor(model))
      throw Error('Choose a PCM16 WAV up to 30 seconds.');
    const view = new DataView(input);
    const id = (offset, name) => Array.from(name).every((ch, i) => view.getUint8(offset + i) === ch.charCodeAt(0));
    const supported = usesNativeRates(model) ? dynamicsRates : [baseRate];
    const label = usesNativeRates(model) ? '44.1, 48, or 96 kHz' : '48 kHz';
    const fail = () => { throw Error('Choose an intact mono or stereo PCM16 WAV at ' + label + '.'); };
    if (!id(0, 'RIFF') || !id(8, 'WAVE') || view.getUint32(4, true) !== input.byteLength - 8) fail();
    let rate = 0, channels = 0, frameBytes = 0, data = 0, size = 0, chunks = 0;
    for (let start = 12; start < input.byteLength;) {
      if (++chunks > 256 || input.byteLength - start < 8) fail();
      const length = view.getUint32(start + 4, true);
      const value = start + 8, next = value + length + (length % 2);
      if (next > input.byteLength) fail();
      if (id(start, 'fmt ')) {
        if (channels || !(length === 16 || length === 18)) fail();
        channels = view.getUint16(value + 2, true);
        frameBytes = channels * 2;
        rate = view.getUint32(value + 4, true);
        if ((length === 18 && view.getUint16(value + 16, true) !== 0) ||
            view.getUint16(value, true) !== 1 || (channels !== 1 && channels !== 2) ||
            !supported.includes(rate) || view.getUint32(value + 8, true) !== rate * frameBytes ||
            view.getUint16(value + 12, true) !== frameBytes || view.getUint16(value + 14, true) !== 16) fail();
      } else if (id(start, 'data')) {
        if (!channels || data || !length || length % frameBytes) fail();
        if (length / frameBytes > secondsLimit * rate) throw Error('Choose a WAV up to 30 seconds.');
        data = value;
        size = length;
      }
      start = next;
    }
    if (!data) fail();
    const next = Array.from({length: channels}, () => makeProcessor(model, rate));
    const out = new Uint8Array(44 + size);
    out.set(new TextEncoder().encode('RIFF'), 0);
    out.set(new TextEncoder().encode('WAVEfmt '), 8);
    out.set(new TextEncoder().encode('data'), 36);
    const dest = new DataView(out.buffer);
    dest.setUint32(4, 36 + size, true);
    dest.setUint32(16, 16, true);
    dest.setUint16(20, 1, true);
    dest.setUint16(22, channels, true);
    dest.setUint32(24, rate, true);
    dest.setUint32(28, rate * frameBytes, true);
    dest.setUint16(32, frameBytes, true);
    dest.setUint16(34, 16, true);
    dest.setUint32(40, size, true);
    let offset = 0;
    return {
      duration: size / (frameBytes * rate), channels, rate, wet: out,
      step(maxBlockFrames) {
        const end = Math.min(size, offset + frameBytes * maxBlockFrames);
        for (; offset < end; offset += frameBytes) {
          for (let ch = 0; ch < channels; ch++) {
            const sample = offset + 2 * ch;
            const y = Math.round(next[ch](view.getInt16(data + sample, true)));
            dest.setInt16(44 + sample, Math.max(-32768, Math.min(32767, y)), true);
          }
        }
        return offset / size;
      },
    };
  }

  function render(input, model) {
    const {step, wet, duration, channels, rate} = startRender(input,model);
    step(secondsLimit * rate);
    return {wet,duration,channels,rate};
  }

  const api = {maxBytesFor, render, startRender, driveProcessor};
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.generatedDynamicsWav = api;
})(globalThis);
