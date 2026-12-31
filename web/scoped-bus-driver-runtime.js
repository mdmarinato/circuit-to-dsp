/* Fixed two-input/six-observation local numerical bench; no audio or plugin claim. */
(() => {
  'use strict';
  const bound=.1, maxFrames=65536;
  function create(identifier,wire=false) {
    const bank=globalThis.scopedBusDriverKernelBank;
    if (!bank || bank.rate!==48000 || bank.factor!==8 || typeof wire!=='boolean' ||
        !Object.hasOwn(bank.profiles,identifier)) throw Error('Unknown verified fixed scoped profile.');
    const taps=bank.taps;
    if(taps.length!==513 || !taps.every(Number.isFinite))throw Error('Invalid fixed FIR bank.');
    const e=bank.profiles[identifier].create(),ctx=e.Circuit_route_init();
    const xhist=Array.from({length:2},()=>new Float64Array(65));
    const yhist=Array.from({length:6},()=>new Float64Array(taps.length));
    const closed=identifier.split("-")[4]==="1";
    let xi=0,yi=0;
    function process(frame) {
      if(!Array.isArray(frame)||frame.length!==2||frame.some(v=>typeof v!=='number'||!Number.isFinite(v)||Math.abs(v)>bound))
        throw Error('Require two finite input voltages within ±0.1 V.');
      for(let j=0;j<2;j++)xhist[j][xi]=frame[j];
      const output=[0,0,0,0,0,0];
      for(let p=0;p<8;p++){
        const input=[0,0];
        for(let k=p;k<taps.length;k+=8){
          const index=(xi-(k-p)/8+65)%65;
          const w=8*taps[k];
          for(let j=0;j<2;j++)input[j]+=w*xhist[j][index];
        }
        let y;
        if(wire)y=[input[0],input[0],input[1],input[1],input[0],input[1]];
        else{
          e.Circuit_route(ctx,...input);
          y=Array.from({length:6},(_,i)=>e["Circuit_route_ret_"+i](ctx));
        }
        if(!y.every(Number.isFinite))throw Error('Nonfinite scoped kernel output.');
        for(let j=0;j<6;j++)yhist[j][yi]=y[j];
        if(p===0)for(let k=0;k<taps.length;k++)for(let j=0;j<6;j++)
          output[j]+=taps[k]*yhist[j][(yi-k+taps.length)%taps.length];
        yi=(yi+1)%taps.length;
      }
      xi=(xi+1)%65;
      if(!output.every(Number.isFinite))throw Error('Nonfinite scoped host output.');
      if(!wire&&(closed?(output[4]!==output[1]||output[5]!==output[3]):(output[4]!==0||output[5]!==0)))throw Error('Fixed terminal relation differs.');
      return output;
    }
    return {process};
  }
  function render(identifier,frames,blocks=null,wire=false) {
    if(!Array.isArray(frames)||!frames.length||frames.length>maxFrames)throw Error('Bounded frames required.');
    const sizes=blocks===null?[frames.length]:blocks;
    if(!Array.isArray(sizes)||sizes.some(n=>!Number.isInteger(n)||n<=0)||sizes.reduce((a,b)=>a+b,0)!==frames.length)
      throw Error('Blocks must cover the exact input.');
    const host=create(identifier,wire),output=[];
    let at=0;
    for(const n of sizes)for(let i=0;i<n;i++)output.push(host.process(frames[at++]));
    return output;
  }
  const api={render};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  if(typeof window!=='undefined')window.scopedBusDriverRuntime=api;
})();
