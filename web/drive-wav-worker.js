/* Same-origin code loaded before choosing a WAV. This worker never sends audio over HTTP. */
'use strict';
importScripts('compressor-wav.js?v=0.10.0-rc.2');

let active;
self.onmessage = ({data}) => {
  if (data.type === 'cancel') {
    if (active?.id === data.id) active = undefined;
    return;
  }
  if (data.type !== 'render') return;
  const {id,dry,model} = data;
  active = undefined;
  try {
    if (model.kind !== 'generated_drive' || !(dry instanceof ArrayBuffer))
      throw Error('Choose a WAV for the generated diode drive.');
    const render = generatedDynamicsWav.startRender(dry,model);
    const job = active = {id};
    let reported = 0;
    function advance() {
      if (active !== job) return;
      try {
        // Yield to cancellation between bounded chunks. Do not reset ADAA
        // history until a different file starts.
        const fraction = render.step(8192);
        if (fraction < 1) {
          const percent = Math.floor(100 * fraction);
          if (percent >= reported + 5) {
            reported = percent;
            self.postMessage({type:'progress',id,percent});
          }
          setTimeout(advance,0);
          return;
        }
        active = undefined;
        const {wet,duration,channels,rate} = render;
        self.postMessage({type:'complete',id,dry,wet,duration,channels,rate},[dry,wet.buffer]);
      } catch (error) {
        active = undefined;
        self.postMessage({type:'failed',id,message:error.message});
      }
    }
    setTimeout(advance,0);
  } catch (error) {
    self.postMessage({type:'failed',id,message:error.message});
  }
};
self.postMessage({type:'ready'});
