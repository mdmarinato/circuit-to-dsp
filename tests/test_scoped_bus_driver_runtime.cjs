const assert=require('node:assert/strict');const {test}=require('node:test');
require('../web/scoped-bus-driver-kernels.js');const h=require('../web/scoped-bus-driver-runtime.js');
const ids=Object.keys(globalThis.scopedBusDriverKernelBank.profiles),routes=[0,0,1,1,0,1];
test('all 32 true six-observation references: terminal relations, wire latency, reset and partition',()=>{
 assert.equal(ids.length,32);
 const x=Array.from({length:257},(_,i)=>[(i*3%127-63)/1024,(i*5%127-63)/1024]);
 for(const id of ids){
   const [,,rail,mask,closed]=id.split('-'),a=h.render(id,x);assert.equal(a.length,x.length);
   assert.ok(a.every(v=>v.length===6&&v.every(Number.isFinite)));
   assert.deepEqual(a,h.render(id,x,[1,32,31,193]));assert.deepEqual(a,h.render(id,x));
   assert.ok(a.every(v=>closed==='1'?v[4]===v[1]&&v[5]===v[3]:v[4]===0&&v[5]===0));
   for(let d=0;d<2;d++){
     const basis=Array.from({length:256},(_,i)=>[d===0&&i===0?.05:0,d===1&&i===0?.05:0]);
     const b=h.render(id,basis),wire=h.render(id,basis,null,true);
     if(mask[d]==='0')assert.ok(b.every(v=>v.every(z=>z===0)));
     for(let j=0;j<6;j++){
       if(routes[j]===d)assert.equal(wire.reduce((best,v,i)=>Math.abs(v[j])>Math.abs(wire[best][j])?i:best,0),64);
       else assert.ok(wire.every(v=>v[j]===0));
     }
   }
 }
});
test('unknown and malformed signal refusals',()=>{
 assert.throws(()=>h.render('unknown',[[0,0]]));
 for(const x of [[],[[0]],[[0,0,0]],[[NaN,0]],[[Infinity,0]],[[.11,0]],[['0',0]]])assert.throws(()=>h.render(ids[0],x));
 assert.throws(()=>h.render(ids[0],[[0,0]],[2]));
});
