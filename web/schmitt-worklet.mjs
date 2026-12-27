/* Local offline prototype; the shipping Studio keyboard does not load this module. */
import { SchmittVoice } from './schmitt-dsp.mjs';

class SchmittOfflineProcessor extends AudioWorkletProcessor {
  constructor({ processorOptions: { notes, events } }) {
    super();
    this.notes = notes;
    this.events = events;
    this.voice = new SchmittVoice(sampleRate);
    this.event = 0;
    this.frame = 0;
  }
  process(_inputs, outputs) {
    const channel = outputs[0][0];
    for (let i = 0; i < channel.length; i++, this.frame++) {
      while (this.events[this.event]?.frame === this.frame) {
        const action = this.events[this.event++];
        if (action.type === 'on') this.voice.on(this.notes[action.note]);
        else if (action.type === 'off') this.voice.off();
        else if (action.type === 'reset') this.voice.reset();
      }
      channel[i] = this.voice.next();
    }
    return this.event < this.events.length || this.voice.note !== null;
  }
}

registerProcessor('schmitt-local-offline', SchmittOfflineProcessor);
