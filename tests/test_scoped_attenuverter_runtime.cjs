const assert=require('node:assert/strict');
const {test}=require('node:test');
require('../web/scoped-attenuverter-kernels.js');
const h=require('../web/scoped-attenuverter-runtime.js');
const ids=Object.keys(globalThis.scopedAttenuverterKernelBank.profiles);
test('all exact 48 two-input profiles, disconnected input, actual wire delay, reset and block continuity',()=>{
 assert.equal(ids.length,48);
 const frames=Array.from({length:257},(_,i)=>[(i*3%127-63)/1024,(i*5%127-63)/1024]);
 for(const id of ids){
   const mask=id.split('-')[2];
   const a=h.render(id,frames);assert.equal(a.length,frames.length);
   assert.ok(a.every(v=>v.length===2&&v.every(Number.isFinite)));
   assert.deepEqual(a,h.render(id,frames,[1,32,31,193]));
   assert.deepEqual(a,h.render(id,frames));
   for(let d=0;d<2;d++){
     const x=Array.from({length:256},(_,i)=>[d===0&&i===0?.05:0,d===1&&i===0?.05:0]);
     const actual=h.render(id,x),wire=h.render(id,x,null,true);
     if(mask[d]==='0')assert.ok(actual.every(v=>v[0]===0&&v[1]===0));
     assert.ok(wire.every(v=>v[0]===v[1]));
     assert.equal(wire.reduce((best,v,i)=>Math.abs(v[0])>Math.abs(wire[best][0])?i:best,0),64);
   }
 }
});
test('unknown profile and malformed input refused',()=>{
 const id=ids[0];
 assert.throws(()=>h.render('unknown',[[0,0]]));
 for(const x of [[],[[0]],[[0,0,0]],[[NaN,0]],[[Infinity,0]],[[.11,0]],[['0',0]]])assert.throws(()=>h.render(id,x));
 assert.throws(()=>h.render(id,[[0,0]],[2]));
});
