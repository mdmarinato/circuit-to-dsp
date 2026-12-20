const assert=require('node:assert/strict');

// Keep the exact same musical input and transport on each route.
module.exports=async function checkGroove(page) {
  const result=await page.evaluate(()=>{
    const controls={part:'band',drums:'break',tempo:108,drumLevel:.48,wet:1,volume:.2,route:'send',
      gain:1,first:'off',second:'off'};
    function circuit(id) {
      const item=library.find(e=>e.id===id);
      return isolated(item.netlist,()=>{
        if (diodeNetwork()) fs=96000;
        build();
        return {C,N,M,Ainv,port:Ainv.port,probe:NI.out,rate:fs};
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
      bypass:rms(compare(0),original('rc-low-pass')),
      parallel:rms(render('rc-low-pass',{wet:0,route:'parallel'}),original('rc-low-pass'))
    };
    // Reverse a fade across 128-frame worklet blocks. A Drive change must not
    // rescale the seven dry samples still in flight from the previous block.
    function mixedRates(a,b) {
      const engine=new PerformanceEngine({mode:'line',config:circuit(a),reference:circuit(b),
        channels:2,controls:{...controls,wet:0,volume:0}});
      const input=[new Float32Array(1024),new Float32Array(1024)];
      input[0][0]=.5;
      input[1][126]=-.75;
      for (let i=256;i<1024;i++) {
        input[0][i]=.3*Math.sin(i*.4);
        input[1][i]=.2*Math.cos(i*.7);
      }
      const pcm=new Float32Array(2048), monitor=input.map(x=>new Float32Array(x.length));
      let peaks;
      for (let start=0;start<1024;start+=128) {
        engine.controls.listenB=(start>=128 && start<384) || start>=512;
        engine.controls.gain=start<128?2:.5;
        const block=channels=>channels.map(x=>x.subarray(start,start+128));
        engine.render(block(input),block(monitor),pcm.subarray(start*2,(start+128)*2));
        if (!start) peaks=[0,1,2,3].map(j=>{
          const trace=engine.scope.filter((_,i)=>i%4===j).map(Math.abs);
          return trace.indexOf(Math.max(...trace));
        });
      }
      const expected=Float32Array.from(pcm,(_,i)=>input[i%2][(i>>1)-7]??0);
      return {peaks,recording:rms(pcm,expected),monitor:monitor.map(x=>rms(x))};
    }
    const rates=[mixedRates('rc-high-pass','diode-clipper'),mixedRates('diode-clipper','rc-high-pass')];
    // Replace A inside one scope window. Only its processed signal fades in.
    function replaceA(settings) {
      const engine=new PerformanceEngine({mode:'riff',channels:1,controls:{...controls,...settings},
        config:circuit('rc-low-pass'),reference:circuit('rc-high-pass')});
      const pcm=new Float32Array(480);
      engine.render([],[new Float32Array(128)],pcm.subarray(0,128));
      engine.configure(circuit('rc-high-pass'));
      engine.render([],[new Float32Array(352)],pcm.subarray(128));
      return {pcm,scope:engine.scope};
    }
    const drums={part:'drums',route:'parallel'};
    const half=replaceA({wet:.5,gain:.25});
    const expected=Float32Array.from(half.pcm,(_,i)=>{
      const fade=i<128?1:Math.min(1,(i-127)/240);
      return .5*(half.scope[4*i]+fade*half.scope[4*i+1]);
    });
    const replacement={
      dry:rms(replaceA({wet:0}).pcm,original('rc-low-pass')),
      parallel:rms(replaceA(drums).pcm,render('rc-low-pass',drums)),
      reference:rms(replaceA({listenB:true}).pcm,high),
      half:rms(half.pcm,expected)
    };
    // Change the audible B twice during one fade. The last selection wins.
    function replaceB() {
      const engine=new PerformanceEngine({mode:'line',channels:1,controls:{...controls,listenB:true},
        config:circuit('rc-low-pass'),reference:circuit('rc-low-pass')});
      const input=Float32Array.from({length:1024},(_,i)=>.2*Math.cos(i*.11));
      const pcm=new Float32Array(input.length);
      for (let i=0;i<input.length;i+=128) {
        if (i===128) engine.setReference(circuit('rc-high-pass'));
        if (i===256) {
          engine.setReference(circuit('rlc-band-pass'));
          engine.setReference(circuit('rc-low-pass'));
        }
        engine.render([input.subarray(i,i+128)],[new Float32Array(128)],pcm.subarray(i,i+128));
      }
      function response(id,start) {
        const samples=simulate(library.find(item=>item.id===id).netlist,input.subarray(start));
        return i=>samples[i-start-7]??0;
      }
      const first=response('rc-low-pass',0), second=response('rc-high-pass',128), last=response('rc-low-pass',368);
      return rms(pcm,Float32Array.from(pcm,(_,i)=>{
        if (i<128) return first(i);
        if (i<368) return first(i)+(second(i)-first(i))*(i-127)/240;
        if (i<608) return second(i)+(last(i)-second(i))*(i-367)/240;
        return last(i);
      }));
    }
    // The scope covers the most recent 480 frames even for short file loops.
    const samples=Float32Array.from({length:173},(_,i)=>.4*Math.sin(i*.3));
    const loop=new PerformanceEngine({mode:'file',samples:[samples],channels:1,
      config:circuit('rc-high-pass'),controls:{...controls,loop:true}});
    const take=new Float32Array(1024);
    loop.render([],[new Float32Array(1024)],take);
    const scopeError=rms(take.slice(-480),Float32Array.from({length:480},
      (_,i)=>loop.scope[4*((i+loop.cursor)%480)+3]));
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
    return {ab,rates,replacement,referenceSwap:replaceB(),scopeError,isolation,low:rms(low),high:rms(high),difference:rms(low,high),
      dry:rms(original('rc-low-pass'),original('rc-high-pass')),
      kit:rms(render('rc-high-pass',{part:'drums'})),
      mute:rms(render('rc-high-pass',{part:'drums',drums:'off'})),
      routing:rms(low,render('rc-low-pass',{route:'parallel'}))};
  });
  assert.ok(result.low>.001 && result.high>.001 && result.difference>.05);
  assert.equal(result.dry,0);
  assert.deepEqual(result.ab,{initial:0,second:0,restored:0,bypass:0,parallel:0});
  for (const rate of result.rates)
    assert.deepEqual(rate,{peaks:[7,7,7,7],recording:0,monitor:[0,0]});
  const {half,...unaffected}=result.replacement;
  assert.deepEqual(unaffected,{dry:0,parallel:0,reference:0});
  assert.ok(half<1e-7,'Only the wet signal should fade in over 240 frames');
  assert.ok(result.referenceSwap<1e-7,'B replacement error: '+result.referenceSwap);
  assert.equal(result.scopeError,0,'Looping must not rewind the trace history');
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
