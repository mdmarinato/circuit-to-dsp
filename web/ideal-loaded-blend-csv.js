/* Numerical data adapter for the four-input ideal blend. No capture or playback. */
(function(){
  "use strict";
  const runtime=globalThis.idealLoadedBlendRuntime;
  const csv=typeof module!=="undefined"&&module.exports?require("./scoped-signal-csv.js"):window.scopedSignalCsv;
  if(!runtime||!csv)throw Error("Ideal reference runtime unavailable.");
  const rate=48000;
  function controls(values){
    if(!Array.isArray(values)||values.length!==2)throw Error("Require two electrical fractions.");
    const checked=[];
    for(let i=0;i<2;i++){
      const d=Object.getOwnPropertyDescriptor(values,String(i)),v=d?.value;
      if(!d||!Object.prototype.hasOwnProperty.call(d,"value")||!Number.isFinite(v)||v<0||v>1)
        throw Error("Electrical fraction outside [0,1].");
      checked.push(v);
    }
    return checked;
  }
  function run(text,position,confirmedRate){
    const p=controls(position);
    const frames=csv.parse(text,4,confirmedRate);
    const output=runtime.render(frames.map(v=>[...v,...p]));
    if(output.length!==frames.length)throw Error("Invalid output length.");
    const peak=[0,0],sum=[0,0];
    for(const row of output){
      if(!Array.isArray(row)||row.length!==2||!row.every(Number.isFinite))throw Error("Invalid output.");
      for(let i=0;i<2;i++){peak[i]=Math.max(peak[i],Math.abs(row[i]));sum[i]+=row[i]*row[i];}
    }
    const number=v=>Object.is(v,-0)?"-0":v.toString();
    return {frames:output.length,rate,latency:0,position:p,peak,rms:sum.map(v=>Math.sqrt(v/output.length)),
      csv:"out1,out2\n"+output.map(row=>row.map(number).join(",")).join("\n")+"\n"};
  }
  function fixture(){return csv.csv(csv.fixture("loaded-blend"),4);}
  const api=Object.freeze({run,fixture,rate,maxBytes:csv.maxBytes});
  globalThis.idealLoadedBlendCsv=api;
  if(typeof module!=="undefined"&&module.exports)module.exports=api;
})();
