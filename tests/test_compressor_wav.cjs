const {test}=require("node:test");
const assert=require("node:assert/strict");
const {render,maxBytes}=require("../web/compressor-wav.js");
const model={kind:"generated_compressor",attack_ms:10,release_ms:80,threshold_volts:.25,reduction_exponent:.75};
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

const leveler={
  kind:"generated_leveler",fast_ms:35,slow_ms:650,fast_weight:1.8,slow_weight:.85
};
test("leveler uses pre-update gain, preserves extremes from reset, and starts each file clean",()=>{
  const b=wav(5), v=new DataView(b);
  const input=[-32768,32767,-30000,0,24000];
  for(const [i,x] of input.entries())v.setInt16(44+2*i,x,true);
  const expected=input.map((pcm,i)=>{
    const history=ms=>input.slice(0,i).reduce((state,x,j)=>state+
      Math.abs(x/32768)*(1-Math.exp(-1/(48*ms)))*Math.exp(-(i-1-j)/(48*ms)),0);
    return Math.round(pcm*Math.exp(-1.8*history(35)-.85*history(650)));
  });
  const once=render(b,leveler).wet, out=new DataView(once.buffer);
  assert.deepEqual(input.map((_,i)=>out.getInt16(44+2*i,true)),expected);
  assert.deepEqual(render(b,leveler).wet,once);
  v.setInt16(44,32767,true);
  assert.equal(new DataView(render(b,leveler).wet.buffer).getInt16(44,true),32767);
});

test("leveler accepts bounded models only and rejects ambiguous processor kinds",()=>{
  for(const change of [{slow_ms:NaN},{fast_ms:1},{slow_ms:100},{slow_ms:5001},
    {fast_weight:0},{slow_weight:6},{slow_weight:"1"}])
    assert.throws(()=>render(wav(),{...leveler,...change}),/leveler parameters/);
  assert.doesNotThrow(()=>render(wav(),{...leveler,fast_ms:2,slow_ms:6}));
  assert.doesNotThrow(()=>render(wav(),{...leveler,fast_ms:250,slow_ms:5000}));
  assert.throws(()=>render(wav(),{...model,kind:"generated_schmitt"}),/does not support/);
});
