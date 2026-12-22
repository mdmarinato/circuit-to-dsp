const assert=require("node:assert/strict");
const test=require("node:test");
const fs=require("node:fs");
const vm=require("node:vm");
const text=fs.readFileSync("web/comparison.js","utf8");

function fixture(){
  const elements=new Map();
  function make(){return {dataset:{},attrs:{},value:"io",
    setAttribute(k,v){this.attrs[k]=v;},getContext(){return {clearRect(){},beginPath(){},lineTo(){},stroke(){}};}};}
  function $(k){if(!elements.has(k))elements.set(k,make());return elements.get(k);}
  const buttons=[0,1,2].map(i=>Object.assign(make(),{dataset:{track:String(i)}}));
  const pending=[], sources=[];
  class AudioContext{
    constructor(){this.currentTime=0;this.destination={};}
    resume(){return new Promise(resolve=>pending.push(resolve));}
    createBuffer(){return {copyToChannel(){}};}
    createGain(){return {gain:{value:0,setTargetAtTime(){}},connect(){}};}
    createBufferSource(){
      const n={connect(g){return g;},start(){n.started=true;},stop(){n.stopped=true;}};
      sources.push(n);return n;
    }
  }
  const ctx=vm.createContext({$,AudioContext,studioRate:48000,stopProbeListening(){},window:{},
    comparisonEvidence:{mode:"io"},document:{querySelectorAll:()=>buttons}});
  vm.runInContext(text,ctx);
  vm.runInContext(`drawSignals=()=>[Float64Array.of(.2),Float64Array.of(.1),Float64Array.of(.1)]; pair=true;`,ctx);
  return {$,buttons,pending,sources};
}
test("Stop cancels a pending change after playback started",async()=>{
  const {buttons,pending,sources,$}=fixture();
  const first=buttons[0].onclick(); pending.shift()(); await first;
  const later=buttons[1].onclick(); $("#stop").onclick(); pending.shift()(); await later;
  assert.equal(sources.length,3);
  assert.ok(sources.every(x=>x.stopped));
  assert.equal(buttons[1].attrs["aria-pressed"],"false");
});
test("Only the last track runs when resume completes out of order",async()=>{
  const {buttons,pending,sources}=fixture();
  const first=buttons[0].onclick(), later=buttons[1].onclick();
  pending[1](); await later; pending[0](); await first;
  assert.equal(sources.length,3);
  assert.equal(buttons[1].attrs["aria-pressed"],"true");
});
test("Level match cancels a pending start",async()=>{
  const {buttons,pending,sources,$}=fixture();
  const first=buttons[0].onclick(); $("#match").onchange(); pending.shift()(); await first;
  assert.equal(sources.length,0);
});
