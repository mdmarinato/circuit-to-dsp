/* Generic ideal matched differential FOH profile, not hardware equivalence. */
(function () {
  "use strict";
  const bank = globalThis.idealBalancedCouplingKernels;
  const LOADS = Object.freeze([600,2000,10000,100000]), RATE = 48000, MAX_FRAMES = 65536;
  if (!Array.isArray(bank) || bank.length !== LOADS.length ||
      bank.some((k,i)=>k.loadOhm!==LOADS[i] || k.rateHz!==RATE || typeof k.create!=="function"))
    throw Error("Ideal balanced coupling bank missing or incomplete.");
  function ownValue(array,index) {
    const d=Object.getOwnPropertyDescriptor(array,String(index));
    if (!d || !Object.prototype.hasOwnProperty.call(d,"value")) throw Error("Require dense data arrays.");
    return d.value;
  }
  function validate(samples,partition) {
    if (!Array.isArray(samples) || samples.length<1 || samples.length>MAX_FRAMES)
      throw Error("Require a bounded, nonempty sample array.");
    const clean=[];
    for(let i=0;i<samples.length;i++) {
      const v=ownValue(samples,i);
      if (!Number.isFinite(v) || Math.abs(v)>.1 || (i===0 && v!==0))
        throw Error("Require zero initial input and finite samples within +/-0.1 V.");
      clean.push(v);
    }
    if(partition===undefined) return {clean,parts:[clean.length]};
    if(!Array.isArray(partition)||partition.length<1||partition.length>clean.length)
      throw Error("Invalid block partition.");
    const parts=[];
    let used=0;
    for(let i=0;i<partition.length;i++) {
      const n=ownValue(partition,i);
      if(!Number.isSafeInteger(n)||n<1||n>clean.length-used) throw Error("Invalid block partition.");
      used+=n;parts.push(n);
    }
    if(used!==clean.length) throw Error("Incomplete block partition.");
    return {clean,parts};
  }
  function render(samples,rateHz,loadOhm,partition) {
    if(rateHz!==RATE || !LOADS.includes(loadOhm)) throw Error("Require 48000 Hz and explicit qualified hypothetical load.");
    const {clean,parts}=validate(samples,partition);
    // No state is created until the complete input and block boundaries are validated.
    const kernel=bank[LOADS.indexOf(loadOhm)], api=kernel.create(), ctx=api.Circuit_route_init(), output=[];
    let i=0;
    for(const n of parts)for(let j=0;j<n;j++) {
      api.Circuit_route(ctx,clean[i++]);
      const plus=api.Circuit_route_ret_0(ctx),minus=api.Circuit_route_ret_1(ctx);
      if(!Number.isFinite(plus)||!Number.isFinite(minus)||plus!==-minus)
        throw Error("Invalid matched differential output.");
      output.push([plus,minus]);
    }
    return output;
  }
  const api=Object.freeze({rateHz:RATE,loadsOhm:LOADS,maxFrames:MAX_FRAMES,
    profiles:Object.freeze(bank.map(k=>Object.freeze({loadOhm:k.loadOhm,sourceSha256:k.sourceSha256,
      holdoutQualified:k.holdoutQualified}))),render});
  globalThis.idealBalancedCouplingRuntime=api;
  if(typeof module!=="undefined"&&module.exports)module.exports=api;
})();
