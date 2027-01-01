const test=require("node:test"),assert=require("node:assert/strict");
require("../web/ideal-balanced-coupling-kernels.js");
require("../web/ideal-balanced-coupling-runtime.js");
const adapter=require("../web/ideal-balanced-coupling-csv.js");
const csv=require("../web/scoped-signal-csv.js");
test("single-input fixture includes zero start, three synthetic signals and silence tail",()=>{
  const text=adapter.fixture();
  assert.equal(text,adapter.fixture());
  const x=csv.parse(text,1,48000);
  assert.equal(x.length,19200);
  assert.equal(x[0][0],0);
  assert(x.slice(12000).every(row=>row[0]===0));
  assert(x.some(row=>Math.abs(row[0])>.04));
  assert.equal(csv.csv(x,1),text);
  for(const load of adapter.loadsOhm){
    const result=adapter.run(text,load,48000);
    assert.equal(result.rate,48000);assert.equal(result.loadOhm,load);assert.equal(result.frames,x.length);
    assert.equal(result.peak[0],result.peak[1]);assert.equal(result.rms[0],result.rms[1]);
    assert(result.peak[0]>0);
    const rows=result.csv.trimEnd().split("\n");
    assert.equal(rows.shift(),"positive_V,negative_V");
    assert.equal(rows.length,x.length);
    for(const row of rows){const [p,n]=row.split(",").map(Number);assert(Number.isFinite(p)&&p===-n);}
  }
});
test("rate, header, explicit load, initial state and complete CSV all refused when invalid",()=>{
  for(const text of ["in1,in2\n0,0\n","in1\n.01\n","in1\n0\n .01\n","in1\n0\n.11\n","in1\n","in1\n0\nNaN\n"])
    assert.throws(()=>adapter.run(text,600,48000));
  assert.throws(()=>adapter.run("in1\n0\n",600,44100));
  assert.throws(()=>adapter.run("in1\n0\n",undefined,48000));
  assert.equal(adapter.run("in1\n0\n",600,48000).frames,1);
});
