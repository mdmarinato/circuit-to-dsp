const assert=require('node:assert/strict');

// Keep the exact same musical input and transport on each route.
module.exports=async function checkGroove(page) {
  const result=await page.evaluate(()=>{
    const controls={part:'band',drums:'break',tempo:108,drumLevel:.48,wet:1,volume:.2,route:'send',
      gain:1,first:'off',second:'off'};
    function circuit(id) {
      const item=library.find(e=>e.id===id);
      return isolated(item.netlist,()=>{
        build();
        return {C,N,M,Ainv,port:Ainv.port,probe:NI.out,rate:48000};
      });
    }
    function render(id,settings={},reference) {
      const config=circuit(id);
      const engine=new PerformanceEngine({mode:'riff',controls:{...controls,probe:config.probe,...settings},config,reference,channels:1});
      const pcm=new Float32Array(32000);
      const blocks=reference?[[0,8000,false],[8000,24000,true],[24000,32000,false]]:[[0,32000,false]];
      for (const [start,end,listenB] of blocks) {
        engine.controls={...engine.controls,listenB};
        engine.render([], [new Float32Array(end-start)], pcm.subarray(start,end));
      }
      return pcm;
    }
    const rms=(a,b)=>Math.sqrt(a.reduce((total,x,i)=>total+(x-(b?.[i]||0))**2,0)/a.length);
    const low=render('rc-low-pass'), high=render('rc-high-pass');
    const original=id=>render(id,{wet:0});
    // Compare against uninterrupted renders at the same sample indices after each 10 ms fade.
    const compare=wet=>render('rc-low-pass',{wet},circuit('rc-high-pass'));
    const switched=compare(1);
    const ab={
      initial:rms(switched.subarray(0,8000),low),
      second:rms(switched.subarray(8480,24000),high.subarray(8480)),
      restored:rms(switched.subarray(24480),low.subarray(24480)),
      bypass:rms(compare(0),original('rc-low-pass'))
    };
    const isolation=[];
    for (const route of ['send','parallel']) {
      const bass={part:'bass',route}, drums={part:'drums',route};
      const solo=render('rc-low-pass',bass);
      isolation.push({
        bass:rms(solo),
        drumLeak:rms(solo,render('rc-low-pass',{...bass,drums:'off'})),
        houseLeak:rms(solo,render('rc-low-pass',{...bass,drums:'house'})),
        drums:rms(render('rc-low-pass',drums)),
        toneLeak:rms(render('rc-low-pass',{...drums,drumLevel:0}))});
    }
    return {ab,isolation,low:rms(low),high:rms(high),difference:rms(low,high),
      dry:rms(original('rc-low-pass'),original('rc-high-pass')),
      kit:rms(render('rc-high-pass',{part:'drums'})),
      mute:rms(render('rc-high-pass',{part:'drums',drums:'off'})),
      routing:rms(low,render('rc-low-pass',{route:'parallel'}))};
  });
  assert.ok(result.low>.001 && result.high>.001 && result.difference>.05);
  assert.equal(result.dry,0);
  assert.deepEqual(result.ab,{initial:0,second:0,restored:0,bypass:0});
  assert.ok(result.kit>.001 && result.routing>.005);
  assert.equal(result.mute,0);
  for (const mix of result.isolation) {
    assert.ok(mix.bass>.001 && mix.drums>.001);
    assert.equal(mix.drumLeak,0);
    assert.equal(mix.houseLeak,0);
    assert.equal(mix.toneLeak,0);
  }
  console.log('Matched groove, RMS in full-scale units',result);
};
