/* Experimental sample-domain counterpart of the generated Schmitt C99 voice.
 * Prepare note tables outside the audio callback. Nothing is wired to Studio yet.
 */
const size = 8192, harmonics = 256, tau = 2 * Math.PI;
const validRate = rate => Number.isFinite(rate) && rate >= 44100 && rate <= 96000;

export function prepareNote(partials, midi, rate) {
  if (!validRate(rate) || !Number.isInteger(midi) || midi < 48 || midi > 96
      || partials?.length !== harmonics * 2)
    throw new RangeError('Invalid Schmitt note parameters.');
  let amplitude = 0;
  for (let i = 0; i < partials.length; i += 2)
    amplitude += Math.hypot(partials[i], partials[i + 1]);
  if (!(amplitude > 0 && amplitude <= .601))
    throw new RangeError('Invalid Schmitt partials.');
  const frequency = 440 * 2 ** ((midi - 69) / 12);
  const weights = new Float64Array(partials.length);
  let count = 0;
  for (let k = 1; k <= harmonics; k++) {
    const relative = k * frequency / rate;
    if (relative >= .45) break;
    const taper = relative <= .4 ? 1 : .5 + .5 * Math.cos((tau / 2) * ((relative - .4) / .05));
    weights[2 * (k - 1)] = taper * partials[2 * (k - 1)];
    weights[2 * (k - 1) + 1] = taper * partials[2 * (k - 1) + 1];
    count = k;
  }
  const samples = new Float32Array(size + 1);
  for (let i = 0; i < size; i++) {
    const angle = tau * i / size, c = Math.cos(angle), s = Math.sin(angle);
    let a = 1, b = 0, sample = 0;
    for (let k = 0; k < count; k++) {
      const next = a * c - b * s;
      b = a * s + b * c;
      a = next;
      sample += weights[2 * k] * a + weights[2 * k + 1] * b;
    }
    samples[i] = sample;
  }
  samples[size] = samples[0];
  return { samples, rate, step: size * frequency / rate };
}

function lookup(note, phase) {
  const i = phase | 0, f = phase - i;
  return note.samples[i] + f * (note.samples[i + 1] - note.samples[i]);
}
function advance(note, phase) {
  phase += note.step;
  return phase >= size ? phase - size : phase;
}

export class SchmittVoice {
  constructor(rate) {
    if (!validRate(rate)) throw new RangeError('Unsupported Schmitt sample rate.');
    this.rate = rate;
    this.blendFrames = Math.ceil(.003 * rate);
    this.reset();
  }
  reset() {
    this.note = this.previous = null;
    this.phase = this.previousPhase = this.level = this.target = this.delta = 0;
    this.ramp = this.blend = 0;
  }
  envelope(target, seconds) {
    this.ramp = Math.ceil(seconds * this.rate);
    this.target = target;
    this.delta = (target - this.level) / this.ramp;
  }
  on(note) {
    if (!note || note.rate !== this.rate || note.samples?.length !== size + 1
        || !Number.isFinite(note.step) || note.step <= 0 || note.step >= size / 2
        || (this.previous && note !== this.note)) return false;
    if (this.note && this.note !== note && this.level > 0) {
      this.previous = this.note;
      this.previousPhase = this.phase;
      this.blend = 0;
    }
    if (this.note !== note) this.phase = 0;
    this.note = note;
    if (this.target !== .7) this.envelope(.7, .008);
    return true;
  }
  off() {
    if (this.note && this.target !== 0) this.envelope(0, .018);
  }
  next() {
    if (!this.note) return 0;
    let x = lookup(this.note, this.phase);
    this.phase = advance(this.note, this.phase);
    if (this.previous) {
      const mix = this.blend / this.blendFrames;
      const old = lookup(this.previous, this.previousPhase);
      this.previousPhase = advance(this.previous, this.previousPhase);
      x = old + mix * (x - old);
      if (++this.blend >= this.blendFrames) this.previous = null;
    }
    const y = x * this.level;
    if (this.ramp) {
      this.level += this.delta;
      if (--this.ramp === 0) {
        this.level = this.target;
        if (!this.target) this.note = this.previous = null;
      }
    }
    return y;
  }
}
