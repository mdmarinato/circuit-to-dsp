const test=require("node:test"),assert=require("node:assert/strict");
require("../web/ideal-loaded-blend-kernel.js");
require("../web/ideal-loaded-blend-runtime.js");
const u=require("../web/ideal-loaded-blend-csv.js");
const shared=require("../web/scoped-signal-csv.js");
test("four independent synthetic inputs, exact rate and two-output CSV",()=>{
  const text=u.fixture(),f=shared.parse(text,4,48000);
  assert.equal(f.length,9600);assert.equal(f[0].length,4);
  for(let i=0;i<4;i++)assert.ok(f.some(row=>row[i]!==0));
  assert.notDeepEqual(f.map(x=>x[0]),f.map(x=>x[2]));
  const result=u.run(text,[.25,.75],48000);
  assert.equal(result.frames,9600);assert.equal(result.latency,0);
  assert.equal(result.csv.split("\n")[0],"out1,out2");assert.equal(result.csv.split("\n").length,9602);
  assert.deepEqual(result,u.run(text,[.25,.75],48000));
});
test("input rate, precise headers and controls fail closed",()=>{
  const sample="in1,in2,in3,in4\n.05,0,0,0\n0,0,.05,0\n";
  const result=u.run(sample,[1,1],48000);
  const out=result.csv.trim().split("\n").slice(1).map(v=>v.split(",").map(Number));
  assert.equal(out[0][1],0);assert.equal(out[1][0],0);
  assert.ok(out[0][0]>.03&&out[1][1]>.03);
  assert.throws(()=>u.run(sample,[1,1],44100),/48000/);
  assert.throws(()=>u.run(sample.replace("in4","wrong"),[1,1],48000),/header/);
  assert.throws(()=>u.run(sample.replace(".05",".5"),[1,1],48000),/Voltage/);
  assert.throws(()=>u.run(sample,[1,NaN],48000),/fraction/);
  assert.throws(()=>u.run(sample,Array(2),48000),/fraction/);
});
