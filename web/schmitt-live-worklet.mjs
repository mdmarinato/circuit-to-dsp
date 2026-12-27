/* Local, opt-in keyboard processor. The regular Studio does not serve it. */
import { SchmittVoice } from './schmitt-dsp.mjs';

class SchmittLiveProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.voice = new SchmittVoice(sampleRate);
    this.notes = new Map();
    this.pending = undefined;
    this.port.onmessage = ({data}) => {
      switch (data.type) {
        case 'note':
          if (data.note) this.notes.set(data.midi, data.note);
          this.pending = this.notes.get(data.midi);
          break;
        case 'off':
          this.pending = undefined;
          this.voice.off();
          break;
        case 'clear':
          this.notes.clear();
          // falls through: a new circuit cannot inherit the old voice
        case 'panic':
          this.pending = undefined;
          this.voice.reset();
      }
    };
  }
  process(_inputs, outputs) {
    const channel = outputs[0][0];
    if (this.pending && this.voice.on(this.pending)) this.pending = undefined;
    for (let i = 0; i < channel.length; i++) channel[i] = this.voice.next();
    return true;
  }
}

registerProcessor('schmitt-local-live', SchmittLiveProcessor);
