/* Bounded local numerical signal data utilities, never reads a file or audio. */
(()=>{
  'use strict';
  const maxFrames=65536,maxBytes=8*1024*1024,maxVolts=.1,rate=48000;
  function header(channels){
    if(![1,2,4,6].includes(channels))throw Error('Unsupported fixed channel count.');
    return Array.from({length:channels},(_,i)=>'in'+(i+1)).join(',');
  }
  function parse(text,channels,confirmedRate){
    const h=header(channels);
    if(confirmedRate!==rate)throw Error('Explicit 48000 Hz required.');
    if(typeof text!=='string'||!text.length||text.length>maxBytes||/[^\x00-\x7f]/.test(text))throw Error('Require bounded ASCII CSV.');
    const rows=text.split(/\r\n|\n|\r/);
    if(rows.at(-1)==='')rows.pop();
    if(rows.shift()!==h||!rows.length||rows.length>maxFrames)throw Error('Require exact header and bounded frames.');
    const number=/^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?$/;
    return rows.map(row=>{
      const fields=row.split(',');
      if(fields.length!==channels||fields.some(v=>!number.test(v)))throw Error('Require exact plain numeric fields.');
      const values=fields.map(Number);
      if(values.some(v=>!Number.isFinite(v)||Math.abs(v)>maxVolts))throw Error('Voltage outside ±0.1 V.');
      return values;
    });
  }
  function fixture(kind="attenuverter"){
    // Independent coherent synthetic excitation of two channels, not a recording.
    if(!["attenuverter","bus-driver","loaded-blend"].includes(kind))throw Error("Unknown synthetic fixture.");
    const tones=kind==="loaded-blend"?[[230,7130],[710,10310],[1370,13270],[2390,16430]]:kind==="bus-driver"?[[1130,17930],[2570,15170]]:[[570,19130],[1930,16870]],amps=[.025,.015],rows=[];
    for(let i=0;i<9600;i++)rows.push(tones.map(fs=>Number(fs.reduce((sum,h,j)=>sum+amps[j]*Math.sin(2*Math.PI*h*i/rate),0).toFixed(9))));
    return rows;
  }
  const numericText=v=>Object.is(v,-0)?'-0':v.toString();
  function csv(frames,channels){
    const h=header(channels);
    if(!Array.isArray(frames)||!frames.length||frames.length>maxFrames||
       frames.some(r=>!Array.isArray(r)||r.length!==channels||r.some(v=>typeof v!=='number'||!Number.isFinite(v)||Math.abs(v)>maxVolts)))
       throw Error('Require exact bounded voltage frames.');
    return h+'\n'+frames.map(r=>r.map(numericText).join(',')).join('\n')+'\n';
  }
  function render(runtime,identifier,frames,channels,names=["out1","out2"]){
    const allowedNames=[["out1","out2"],["cvfront","cvbusbuffer","gatefront","gatebusbuffer","buscv","busgate"]];
    if(!allowedNames.some(v=>JSON.stringify(v)===JSON.stringify(names)))throw Error("Unknown output observation columns.");
    // Validate every input before the fixed runtime is touched; do not silently mix.
    csv(frames,channels);
    if(typeof runtime?.render!=='function')throw Error('Fixed runtime unavailable.');
    const output=runtime.render(identifier,frames);
    if(!Array.isArray(output)||output.length!==frames.length)throw Error('Invalid output length.');
    const peak=Array(names.length).fill(0),squares=Array(names.length).fill(0);
    for(const row of output){
      if(!Array.isArray(row)||row.length!==names.length||row.some(v=>typeof v!=='number'||!Number.isFinite(v)))throw Error('Invalid output frame.');
      row.forEach((v,i)=>{peak[i]=Math.max(peak[i],Math.abs(v));squares[i]+=v*v;});
    }
    if(squares.some(v=>!Number.isFinite(v)))throw Error('Nonfinite output measurement.');
    return {identifier,frames:output.length,latency:64,peak,rms:squares.map(v=>Math.sqrt(v/output.length)),
            csv:names.join(',')+'\n'+output.map(r=>r.map(numericText).join(',')).join('\n')+'\n'};
  }
  const api=Object.freeze({parse,fixture,csv,render,maxBytes,maxFrames});
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  if(typeof window!=='undefined')window.scopedSignalCsv=api;
})();
