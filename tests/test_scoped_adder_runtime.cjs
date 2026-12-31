const assert=require('node:assert/strict');
const {test}=require('node:test');
require('../web/scoped-adder-kernels.js');
const {render}=require('../web/scoped-adder-runtime.js');
test('actual compiled six-channel runtime fixed paths, wire delay and block reset',()=>{
  for(const id of Object.keys(globalThis.scopedAdderKernelBank.profiles)){
    for(let d=0;d<6;d++){
      const input=Array.from({length:256},(_,i)=>Array.from({length:6},(_,j)=>i===0&&j===d?.1:0));
      const out=render(id,input),blocked=render(id,input,[1,7,31,217]);
      assert.deepEqual(out,blocked);
      assert.deepEqual(out,render(id,input));
      assert.ok(out.every(row=>row[1-Math.floor(d/3)]===0));
      assert.ok(Math.max(...out.map(row=>Math.abs(row[Math.floor(d/3)])))>.01);
      const wire=render(id,input,null,true).map(row=>Math.abs(row[Math.floor(d/3)]));
      assert.equal(wire.indexOf(Math.max(...wire)),64);
    }
  }
});
test('unknown scope and malformed frame refused',()=>{
  const id='adder-12-470-5600-100000';
  for(const x of [[[1,0,0,0,0,0]],[[0,0,0,0,0]],[[0,0,0,0,0,NaN]]])assert.throws(()=>render(id,x));
  assert.throws(()=>render('unknown',[[0,0,0,0,0,0]]));
  assert.throws(()=>render(id,[[0,0,0,0,0,0]],[2]));
});
