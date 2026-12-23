const {test}=require("node:test");
const assert=require("node:assert/strict");
const {render,startRender,maxBytesFor}=require("../web/compressor-wav.js");
const model={kind:"generated_compressor",attack_ms:10,release_ms:80,threshold_volts:.25,reduction_exponent:.75};
function wav(frames=6,channels=1,rate=48000){
  const b=new ArrayBuffer(44+frames*2*channels), v=new DataView(b);
  new Uint8Array(b).set(new TextEncoder().encode("RIFF0000WAVEfmt "));
  new Uint8Array(b).set(new TextEncoder().encode("data"),36);
  for (const [at,x] of [[4,b.byteLength-8],[16,16],[24,rate],[28,rate*2*channels],[40,frames*2*channels]]) v.setUint32(at,x,true);
  for (const [at,x] of [[20,1],[22,channels],[32,2*channels],[34,16]]) v.setUint16(at,x,true);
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
  assert.throws(()=>render(new ArrayBuffer(maxBytesFor(model)+1),model),/30 seconds/);
});

test("ambiguous, truncated and incompatible layouts are rejected",()=>{
  for(const [offset,n,wide] of [[20,3],[22,2],[24,44100,true],[28,1,true],[32,4],[34,24],[40,1,true],[40,4294967295,true]]) {
    const b=wav(), v=new DataView(b);
    wide?v.setUint32(offset,n,true):v.setUint16(offset,n,true);
    assert.throws(()=>render(b,model),/intact mono or stereo PCM16/);
  }
  assert.throws(()=>render(wav().slice(0,-1),model),/intact mono or stereo PCM16/);
  const duplicate=new Uint8Array(68);
  duplicate.set(new Uint8Array(wav()));
  duplicate.set(new TextEncoder().encode('data'),56);
  const view=new DataView(duplicate.buffer);
  view.setUint32(4,60,true);
  view.setUint32(60,4,true);
  assert.throws(()=>render(duplicate.buffer,model),/intact mono or stereo PCM16/);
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


test("stereo rendering preserves each independent mono history and frame boundaries",()=>{
  const drive={
    kind:"generated_drive",resistance_ohms:4700,isat_amperes:1e-9,
    emission_coefficient:1.8,temperature_c:27,processing:"first_order_adaa"
  };
  const count=9001, left=wav(count), right=wav(count), stereo=wav(count,2);
  const lview=new DataView(left), rview=new DataView(right), sview=new DataView(stereo);
  for(let i=0;i<count;i++){
    const l=i<7000?(i%2?-32768:32767):0, r=i<4000?1200:i<8000?-1000:20000;
    lview.setInt16(44+2*i,l,true);rview.setInt16(44+2*i,r,true);
    sview.setInt16(44+4*i,l,true);sview.setInt16(46+4*i,r,true);
  }
  for(const effect of [model,leveler,drive]){
    const job=startRender(stereo,effect);
    assert.equal(job.channels,2);
    assert.equal(job.duration,count/48000);
    assert.equal(job.step(8192),8192/count);
    assert.equal(job.step(8192),1);
    const lv=new DataView(render(left,effect).wet.buffer), rv=new DataView(render(right,effect).wet.buffer);
    const out=new DataView(job.wet.buffer);
    assert.equal(out.getUint16(22,true),2);
    assert.equal(out.getUint32(28,true),192000);
    assert.equal(out.getUint16(32,true),4);
    for(let i=0;i<count;i++){
      assert.equal(out.getInt16(44+4*i,true),lv.getInt16(44+2*i,true),`left frame ${i}`);
      assert.equal(out.getInt16(46+4*i,true),rv.getInt16(44+2*i,true),`right frame ${i}`);
    }
  }
  assert.equal(render(wav(30*48000,2),leveler).duration,30);
  assert.throws(()=>render(wav(30*48000+1,2),leveler),/30 seconds/);
  const partial=wav(4,2), pview=new DataView(partial);
  pview.setUint32(40,14,true);
  assert.throws(()=>render(partial,leveler),/intact mono or stereo PCM16/);
});

test("native rate is preserved with a per-rate duration cap and rate/profile allowlist",()=>{
  const drive={
    kind:"generated_drive",resistance_ohms:4700,isat_amperes:1e-9,
    emission_coefficient:1.8,temperature_c:27,processing:"first_order_adaa"
  };
  for(const rate of [44100,48000,96000]){
    for(const effect of [model,leveler]){
      const result=render(wav(30*rate,2,rate),effect);
      const header=new DataView(result.wet.buffer);
      assert.equal(result.rate,rate);
      assert.equal(result.duration,30);
      assert.equal(header.getUint32(24,true),rate);
      assert.equal(header.getUint32(28,true),rate*4);
      assert.throws(()=>render(wav(30*rate+1,2,rate),effect),/30 seconds/);
    }
  }
  for(const rate of [32000,88200,192000])
    assert.throws(()=>render(wav(1,1,rate),model),/44\.1, 48, or 96 kHz/);
  for(const rate of [44100,96000])
    assert.throws(()=>render(wav(1,1,rate),drive),/at 48 kHz/);
  assert.ok(maxBytesFor(drive)<maxBytesFor(model));
  assert.throws(()=>render(new ArrayBuffer(maxBytesFor(drive)+1),drive),/30 seconds/);
});
