const assert=require('node:assert/strict');

// Keep the exact same musical input and transport on each route.
module.exports=async function checkGroove(page) {
  const result=await page.evaluate(()=>{
    const controls={part:'band',drums:'break',tempo:108,drumLevel:.48,wet:1,volume:.2,route:'send',
      gain:1,first:'off',second:'off'};
    function render(id,settings={}) {
      const item=library.find(e=>e.id===id);
      const config=isolated(item.netlist,()=>{
        build();
        return {C,N,M,Ainv,port:Ainv.port,probe:NI.out,rate:48000};
      });
      const engine=new PerformanceEngine({mode:'riff',controls:{...controls,probe:config.probe,...settings},config,channels:1});
      const pcm=new Float32Array(32000);
      engine.render([], [new Float32Array(pcm.length)], pcm);
      return pcm;
    }
    const rms=(a,b)=>Math.sqrt(a.reduce((total,x,i)=>total+(x-(b?.[i]||0))**2,0)/a.length);
    const low=render('rc-low-pass'), high=render('rc-high-pass');
    const original=id=>render(id,{wet:0});
    return {low:rms(low),high:rms(high),difference:rms(low,high),
      dry:rms(original('rc-low-pass'),original('rc-high-pass')),
      kit:rms(render('rc-high-pass',{part:'drums'})),
      mute:rms(render('rc-high-pass',{part:'drums',drums:'off'})),
      routing:rms(low,render('rc-low-pass',{route:'parallel'}))};
  });
  assert.ok(result.low>.001 && result.high>.001 && result.difference>.05);
  assert.equal(result.dry,0);
  assert.ok(result.kit>.001 && result.routing>.005);
  assert.equal(result.mute,0);
  console.log('Matched groove, RMS in full-scale units',result);
};
