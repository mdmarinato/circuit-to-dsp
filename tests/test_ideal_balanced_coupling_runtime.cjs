const test=require("node:test"),assert=require("node:assert/strict"),vm=require("node:vm"),fs=require("node:fs");
require("../web/ideal-balanced-coupling-kernels.js");
const runtime=require("../web/ideal-balanced-coupling-runtime.js");
test("actual static FOH route agrees with independent continuous convolution for each load",()=>{
  const x=[0,...Array.from({length:2047},(_,i)=>.04*Math.sin(i*.231)+.03*Math.cos(i*.017))];
  for(const load of runtime.loadsOhm){
    const y=runtime.render(x,48000,load);
    assert.deepEqual(y,runtime.render(x,48000,load,[1,127,512,1408]));
    assert.deepEqual(y,runtime.render(x,48000,load));
    // Piecewise-linear forcing of the capacitor voltage, independent expression.
    const half=load/2, tau=5e-6/(1/10000+1/(1000+half)),dt=1/48000;
    let cap=0;
    for(let i=0;i<x.length;i++){
      if(i>0){
        const slope=(x[i]-x[i-1])/dt;
        cap=x[i]-slope*tau+(cap-x[i-1]+slope*tau)*Math.exp(-dt/tau);
      }
      const p=(x[i]-cap)*half/(1000+half);
      assert(Math.abs(y[i][0]-p)<2e-9);
      assert(y[i][0]===-y[i][1]);
    }
  }
});
test("reject incomplete, nonnumeric, out of scope and getter inputs before constructing a state",()=>{
  let creates=0;
  const context={idealBalancedCouplingKernels:globalThis.idealBalancedCouplingKernels.map(k=>({...k,create(){creates++;return k.create();}}))};
  vm.createContext(context);
  vm.runInContext(fs.readFileSync(require.resolve("../web/ideal-balanced-coupling-runtime.js"),"utf8"),context);
  const r=context.idealBalancedCouplingRuntime;
  const accessor=[0,.02];Object.defineProperty(accessor,"1",{get(){throw Error("getter invoked");}});
  for(const x of [[],[.01,0],[0,.100001],[0,NaN],[0,Infinity],[0,".01"],[0,true],Array(2),accessor,new Float32Array([0])])
    assert.throws(()=>r.render(x,48000,600),/Require|dense/);
  for(const pair of [[44100,600],[48000,601],[48000,"600"],[48000,undefined],[undefined,600]])
    assert.throws(()=>r.render([0],...pair),/explicit/);
  for(const p of [[],[1],[0,2],[1,2],[.5,1.5],Array(1)])
    assert.throws(()=>r.render([0,.01],48000,600,p),/partition|dense/);
  assert.equal(creates,0);
  assert.equal(r.render([0,.01],48000,600).length,2);
  assert.equal(creates,1);
});
