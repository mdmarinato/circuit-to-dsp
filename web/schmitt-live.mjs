/* Prepare tables on the UI thread, never from AudioWorklet process(). */
import { prepareNote } from './schmitt-dsp.mjs';

export async function loadLiveSchmitt(context) {
  if (!context.audioWorklet || typeof AudioWorkletNode !== 'function'
      || context.sampleRate < 44100 || context.sampleRate > 96000)
    throw Error('Experimental audio is unavailable.');
  await context.audioWorklet.addModule(new URL('./schmitt-live-worklet.mjs', import.meta.url));
  return onError => {
    const node = new AudioWorkletNode(context, 'schmitt-local-live', {
      numberOfInputs: 0, numberOfOutputs: 1, outputChannelCount: [1],
    });
    const gain = context.createGain(), sent = new Set();
    node.addEventListener('processorerror', onError);
    node.connect(gain).connect(context.destination);
    return {
      note(partials, midi) {
        if (sent.has(midi)) {
          node.port.postMessage({type: 'note', midi});
        } else {
          const note = prepareNote(partials, midi, context.sampleRate);
          node.port.postMessage({type: 'note', midi, note}, [note.samples.buffer]);
          sent.add(midi);
        }
      },
      off() { node.port.postMessage({type: 'off'}); },
      reset() { node.port.postMessage({type: 'panic'}); },
      clear() { sent.clear(); node.port.postMessage({type: 'clear'}); },
      close() {
        node.removeEventListener('processorerror', onError);
        node.disconnect();
        gain.disconnect();
        node.port.close();
      },
    };
  };
}
