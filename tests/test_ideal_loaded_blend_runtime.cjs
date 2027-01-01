const test = require("node:test");
const assert = require("node:assert/strict");
require("../web/ideal-loaded-blend-kernel.js");
const runtime = require("../web/ideal-loaded-blend-runtime.js");
function independent(l, r, f) {
  function divider(x, part) {
    const effective = part === 0 ? 0 : 1/(1/(part*100000)+1/100000);
    return x*effective/(100000+effective);
  }
  return 2.2*(divider(l,f)+divider(r,1-f))*100000/101000;
}
test("static compiled route, independent controls and exact partition",()=>{
  const x=[];
  for(const a of [0,.25,.5,.75,1])for(const b of [0,.25,.5,.75,1])
    for(let k=0;k<4;k++)x.push([...[0,1,2,3].map(i=>i===k?1:0),a,b]);
  const y=runtime.render(x);
  assert.deepEqual(y,runtime.render(x,[1,23,76]));
  assert.deepEqual(y,runtime.render(x));
  for(let i=0;i<x.length;i++){
    const [l,r,l2,r2,a,b]=x[i];
    assert.ok(Math.abs(y[i][0]-independent(l,r,a))<2e-6);
    assert.ok(Math.abs(y[i][1]-independent(l2,r2,b))<2e-6);
    assert.equal(y[i][i%4<2?1:0],0);
  }
});
test("reject complete invalid blocks before returning any output",()=>{
  const good=[0,0,0,0,.5,.5];
  const sparse=Array(6);sparse[4]=.5;sparse[5]=.5;
  const accessor=good.slice();Object.defineProperty(accessor,"0",{get(){throw Error("getter invoked");}});
  for(const bad of [[],[good,[2,0,0,0,.5,.5]],[good,[0,0,0,0,1.1,.5]],[good,sparse],[good,accessor],Array(1),[good,[0,0,0,0,NaN,.5]],[good,[true,0,0,0,.5,.5]]]){
    assert.throws(()=>runtime.render(bad),/bounded|scope|dense|Require/);
  }
  for(const p of [[0,1],[2],[.5,.5],[],Array(1)])assert.throws(()=>runtime.render([good],p),/partition|dense/);
  assert.deepEqual(runtime.render([good]),[[0,0]]);
});
