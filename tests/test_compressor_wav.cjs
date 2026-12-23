const {test}=require("node:test");
const assert=require("node:assert/strict");
const {render,maxBytes}=require("../web/compressor-wav.js");
const model={attack_ms:10,release_ms:80,threshold_volts:.25,reduction_exponent:.75};
function wav(frames=6){
  const b=new ArrayBuffer(44+frames*2), v=new DataView(b);
  new Uint8Array(b).set(new TextEncoder().encode("RIFF0000WAVEfmt "));
  new Uint8Array(b).set(new TextEncoder().encode("data"),36);
  for (const [at,x] of [[4,b.byteLength-8],[16,16],[24,48000],[28,96000],[40,frames*2]]) v.setUint32(at,x,true);
  for (const [at,x] of [[20,1],[22,1],[32,2],[34,16]]) v.setUint16(at,x,true);
  return b;
}

test("unit gain preserves signed PCM below the knee, including the first transient",()=>{
  const b=wav();
  const v=new DataView(b);
  for(const [i,x] of [-32768,32767,-11,0,1,34].entries())v.setInt16(44+i*2,x,true);
  assert.deepEqual(render(b,model).wet,new Uint8Array(b));
});

test("duration and byte limits are enforced separately",()=>{
  assert.equal(render(wav(30*48000),model).duration,30);
  assert.throws(()=>render(wav(30*48000+1),model),/30 seconds/);
  assert.throws(()=>render(new ArrayBuffer(maxBytes+1),model),/30 seconds/);
});

test("ambiguous, truncated and incompatible layouts are rejected",()=>{
  for(const [offset,n,wide] of [[20,3],[22,2],[24,44100,true],[28,1,true],[32,4],[34,24],[40,1,true],[40,4294967295,true]]) {
    const b=wav(), v=new DataView(b);
    wide?v.setUint32(offset,n,true):v.setUint16(offset,n,true);
    assert.throws(()=>render(b,model),/intact mono PCM16/);
  }
  assert.throws(()=>render(wav().slice(0,-1),model),/intact mono PCM16/);
  const duplicate=new Uint8Array(68);
  duplicate.set(new Uint8Array(wav()));
  duplicate.set(new TextEncoder().encode('data'),56);
  const view=new DataView(duplicate.buffer);
  view.setUint32(4,60,true);
  view.setUint32(60,4,true);
  assert.throws(()=>render(duplicate.buffer,model),/intact mono PCM16/);
  assert.throws(()=>render(wav(),{...model,threshold_volts:NaN}),/parameters/);
});
