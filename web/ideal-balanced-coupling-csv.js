/* Local numerical adapter: one differential reference stimulus, not audio capture. */
(function(){
  "use strict";
  const runtime=globalThis.idealBalancedCouplingRuntime;
  const csv=typeof module!=="undefined"&&module.exports?require("./scoped-signal-csv.js"):window.scopedSignalCsv;
  if(!runtime||!csv)throw Error("Ideal balanced reference runtime unavailable.");
  const rate=48000;
  function run(text,loadOhm,confirmedRate){
    const frames=csv.parse(text,1,confirmedRate);
    const output=runtime.render(frames.map(r=>r[0]),confirmedRate,loadOhm);
    if(output.length!==frames.length)throw Error("Invalid output length.");
    const peak=[0,0],sum=[0,0];
    for(const row of output){
      if(!Array.isArray(row)||row.length!==2||!row.every(Number.isFinite)||row[0]!==-row[1])
        throw Error("Invalid differential output.");
      for(let i=0;i<2;i++){peak[i]=Math.max(peak[i],Math.abs(row[i]));sum[i]+=row[i]*row[i];}
    }
    const number=v=>Object.is(v,-0)?"-0":v.toString();
    return {frames:output.length,rate,loadOhm,peak,rms:sum.map(v=>Math.sqrt(v/output.length)),
      csv:"positive_V,negative_V\n"+output.map(row=>row.map(number).join(",")).join("\n")+"\n"};
  }
  function fixture(){
    const frames=[];
    // Bounded engineering probe, includes low, mid and high components and a settling tail.
    for(let i=0;i<19200;i++){
      let v=0;
      if(i<12000){
        const envelope=Math.min(1,i/480,(12000-i)/480);
        v=envelope*(.03*Math.sin(2*Math.PI*31*i/rate)+.021*Math.sin(2*Math.PI*1103*i/rate)+.012*Math.sin(2*Math.PI*17011*i/rate));
      }
      frames.push([Number(v.toFixed(9))]);
    }
    return csv.csv(frames,1);
  }
  const api=Object.freeze({run,fixture,rate,maxBytes:csv.maxBytes,loadsOhm:runtime.loadsOhm});
  globalThis.idealBalancedCouplingCsv=api;
  if(typeof module!=="undefined"&&module.exports)module.exports=api;
})();
