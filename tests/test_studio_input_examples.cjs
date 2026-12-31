const assert = require("node:assert/strict");
const {test} = require("node:test");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const context = vm.createContext({});
vm.runInContext(fs.readFileSync(path.join(__dirname,"../web/dsp-core.js"),"utf8"),context);
test("Triangle and bounded multitone are reproducible synthetic test signals",()=>{
  const tone=context.studioTone;
  assert.equal(tone("triangle",0,1/480),-1);
  assert.ok(Math.abs(tone("triangle",.25,1/480))<1e-12);
  assert.equal(tone("triangle",.5,1/480),1);
  for(let i=0;i<480;i++)assert.ok(Math.abs(tone("multitone",i/480,1/480))<=1);
  const high=tone("multitone",.125,.2);
  assert.ok(Math.abs(high-(Math.sin(Math.PI/4)+.5*Math.sin(Math.PI/2))/1.5)<1e-12);
  assert.equal(tone("multitone",.125,.5),0);
  assert.ok(Math.abs(tone("triangle",.125,.2)+Math.cos(Math.PI/4))<1e-12);
});
test("Local diagnostic sources are bounded, repeatable and refuse unsupported modes",()=>{
  const make=context.testInputSamples;
  for(const kind of ["sine","multitone","sweep","impulse","noise"]){
    const a=make(kind), b=make(kind);
    assert.equal(a.length,96000);
    assert.ok(a.every(x=>Number.isFinite(x)&&Math.abs(x)<=.250001));
    assert.deepEqual(a,b);
    assert.ok(a.some(x=>Math.abs(x)>.1));
  }
  const pulse=make("impulse");
  assert.deepEqual(Array.from(pulse.entries()).filter(([,x])=>x!==0).map(([i])=>i),[2400,26400,50400,74400]);
  assert.throws(()=>make("unknown"));
  assert.throws(()=>make("sine",44100));
});
const {audioInputChoices,audioInputConstraints,createAudioInputPicker}=require("../web/music.js");
test("Audio picker excludes speakers and duplicates, preserves explicit missing choice",()=>{
  const devices=[{kind:"audioinput",deviceId:"default",label:"Default"},{kind:"audioinput",deviceId:"",label:""},
    {kind:"audiooutput",deviceId:"speaker",label:"Speaker"},{kind:"audioinput",deviceId:"mic",label:"USB mic"},
    {kind:"audioinput",deviceId:"mic",label:"Duplicate"},{kind:"audioinput",deviceId:"aux",label:""}];
  assert.deepEqual(audioInputChoices(devices,"aux"),{choices:[{label:"System default",value:""},{label:"USB mic",value:"mic"},{label:"Audio input 2",value:"aux"}],selected:"aux",unavailable:false});
  const missing=audioInputChoices(devices,"removed");
  assert.equal(missing.unavailable,true);
  assert.equal(missing.choices.at(-1).value,"removed");
  assert.deepEqual(audioInputConstraints(2,"aux"),{audio:{echoCancellation:false,autoGainControl:false,noiseSuppression:false,channelCount:2,deviceId:{exact:"aux"}}});
  assert.ok(!("deviceId" in audioInputConstraints(1).audio));
  assert.throws(()=>audioInputConstraints(0));
});
test("Audio inventory ignores stale devices without requesting access",async()=>{
  let open=true, choice="mic";const pending=[],lists=[],errors=[];
  const media={enumerateDevices:()=>new Promise((resolve,reject)=>pending.push({resolve,reject})),
    getUserMedia(){throw Error("Picker must not request capture");}};
  const picker=createAudioInputPicker({devices:()=>media,isOpen:()=>open,selected:()=>choice,onList:v=>lists.push(v),onError:e=>errors.push(e.message)});
  const a=picker.refresh(),b=picker.refresh();
  pending[1].resolve([{kind:"audioinput",deviceId:"mic",label:"Current"}]);await b;
  pending[0].resolve([{kind:"audioinput",deviceId:"old",label:"Stale"}]);await a;
  assert.equal(lists.length,1);assert.equal(lists[0].choices[1].value,"mic");
  const c=picker.refresh();picker.invalidate();open=false;pending[2].reject(Error("old"));await c;
  assert.deepEqual(errors,[]);
  await picker.refresh();assert.equal(pending.length,3);
  open=true;choice="aux";const d=picker.refresh();pending[3].resolve([]);await d;
  assert.equal(lists.at(-1).selected,"aux");assert.equal(lists.at(-1).unavailable,true);
  const e=picker.refresh();pending[4].reject(Error("listing unavailable"));await e;
  assert.deepEqual(errors,["listing unavailable"]);
});
test("Test samples use actual performance engine, loop and stop without capture",()=>{
  vm.runInContext(fs.readFileSync(path.join(__dirname,"../web/performance.js"),"utf8"),context);
  const config={C:[],N:0,M:1,Ainv:[[1]],probe:1,rate:48000};
  const controls={wet:1,volume:1,gain:1,first:"off",second:"off",loop:true,route:"send",part:"band"};
  const Engine=context.PerformanceEngine;
  const source=context.testInputSamples("multitone");
  const engine=new Engine({config,channels:2,controls,mode:"test",samples:[source]});
  const out=[new Float32Array(1024),new Float32Array(1024)],pcm=new Float32Array(2048);
  engine.render([],out,pcm);
  assert.ok(out[0].some(x=>Math.abs(x)>.1));assert.deepEqual(out[0],out[1]);
  assert.ok(out[0].every(x=>Number.isFinite(x)));
  engine.position=source.length-2;
  engine.render([],out,pcm);
  assert.ok(engine.position<1024);assert.ok(!engine.done);
  engine.controls={...controls,loop:false};
  engine.position=source.length+48000;
  engine.render([],out,pcm);
  assert.equal(engine.done,true);
});
