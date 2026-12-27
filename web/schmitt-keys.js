/* Browser-only transposition of the recognized Schmitt oscillator cycle. */
(function (root) {
  'use strict';
  const partialCount=256, startTimeoutMs=3000;
  const keys=['KeyA','KeyW','KeyS','KeyE','KeyD','KeyF','KeyT','KeyG','KeyY','KeyH','KeyU','KeyJ','KeyK'];
  const notes=['C','C♯','D','D♯','E','F','F♯','G','G♯','A','A♯','B','C'];
  const hz=midi=>440*2**((midi-69)/12);

  function readPartials(bytes) {
    if(bytes.byteLength!==8*partialCount)throw Error('The keyboard data was incomplete.');
    const raw=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
    const partials=Array.from({length:2*partialCount},(_,i)=>raw.getFloat32(i*4,true));
    let bound=0;
    for(let i=0;i<partials.length;i+=2)bound+=Math.hypot(partials[i],partials[i+1]);
    if(!Number.isFinite(bound) || bound<=0 || bound>.601)
      throw Error('The keyboard data had an invalid audio level.');
    return partials;
  }

  function waveArrays(partials,midi,rate) {
    const f=hz(midi), cap=Math.min(partialCount,Math.floor(.45*rate/f));
    const real=new Float32Array(cap+1), imag=new Float32Array(cap+1);
    for(let k=1;k<=cap;k++){
      const u=Math.max(0,Math.min(1,(k*f/rate-.4)/.05));
      const taper=.5+.5*Math.cos(Math.PI*u);
      real[k]=partials[2*(k-1)]*taper;
      imag[k]=partials[2*(k-1)+1]*taper;
    }
    return {real,imag};
  }

  function connect(ctx,partials,midi) {
    const {real,imag}=waveArrays(partials,midi,ctx.sampleRate);
    const osc=ctx.createOscillator(), gain=ctx.createGain(), t=ctx.currentTime;
    osc.setPeriodicWave(ctx.createPeriodicWave(real,imag,{disableNormalization:true}));
    osc.frequency.value=hz(midi);
    osc.connect(gain).connect(ctx.destination);
    gain.gain.setValueAtTime(0,t);
    gain.gain.linearRampToValueAtTime(.7,t+.008);
    osc.start(t);
    return {osc,gain,t};
  }

  function mount(panel,beforeSound) {
    const keyboard=panel.querySelector('[data-keys]'), status=panel.querySelector('[data-keys-status]');
    const oct=panel.querySelector('select');
    let partials, context, voice, token=0, held=new Map(), tap, cancelStart;
    const wantsExperiment=panel.hasAttribute?.('data-schmitt-experiment');
    let allowExperiment=wantsExperiment, live, loadLive, liveModule;
    const buttons=keys.map((code,index)=>{
      const el=document.createElement('button');
      el.type='button';
      el.textContent=code.slice(-1);
      el.setAttribute('aria-pressed','false');
      el.addEventListener('click',()=>{
        if(!partials)return;
        keyboard.focus();
        clearTimeout(tap); tap=undefined;
        held.delete('tap'); held.set('tap',index);
        update();
      });
      keyboard.append(el);
      return el;
    });
    function endVoice(){
      if(!voice)return;
      const {osc,gain,t:start}=voice, t=context.currentTime;
      voice=null;
      const level=.7*Math.min(1,Math.max(0,(t-start)/.008));
      gain.gain.cancelScheduledValues(t);
      gain.gain.setValueAtTime(level,t);
      gain.gain.linearRampToValueAtTime(0,t+.018);
      osc.onended=()=>{osc.disconnect();gain.disconnect();};
      osc.stop(t+.021);
    }
    function label(index){
      return notes[index]+(Number(oct.value)+(index===12?1:0));
    }
    function draw(index){
      buttons.forEach((button,i)=>{
        button.setAttribute('aria-pressed',String(i===index));
        button.setAttribute('aria-label',label(i)+' ('+keys[i].slice(-1)+')');
        button.title=label(i);
      });
    }
    function clearStart(){
      if(cancelStart)cancelStart();
      cancelStart=undefined;
    }
    function waitForAudio(ctx){
      const resume=ctx.resume();
      return new Promise((resolve,reject)=>{
        const timer=setTimeout(()=>reject(Error('Audio start timed out.')),startTimeoutMs);
        cancelStart=()=>{clearTimeout(timer);resolve(false);};
        resume.then(
          ()=>{clearTimeout(timer);resolve(true);},
          error=>{clearTimeout(timer);reject(error);}
        );
      });
    }
    function preloadLive(){
      // Loading code alone cannot construct or resume an audio device.
      liveModule ||= import('./schmitt-live.mjs').catch(()=>null);
    }
    function waitForLive(ctx){
      preloadLive();
      loadLive ||= liveModule.then(module=>{
        if(!module)throw Error('Experimental keyboard module unavailable.');
        return module.loadLiveSchmitt(ctx);
      });
      return new Promise((resolve,reject)=>{
        const timer=setTimeout(()=>reject(Error('Experimental audio took too long.')),startTimeoutMs);
        cancelStart=()=>{clearTimeout(timer);resolve(null);};
        loadLive.then(factory=>{clearTimeout(timer);resolve(factory);},
          error=>{clearTimeout(timer);reject(error);});
      });
    }
    function closeLive(){
      if(live)live.close();
      live=undefined;loadLive=undefined;
    }
    function liveFailed(){
      allowExperiment=false;
      closeLive();
      stop();
      panel.setAttribute('data-keys-engine','compatibility');
      status.textContent='Experimental audio stopped. Press a key to use compatibility audio.';
    }
    function stop(){
      ++token; clearStart(); clearTimeout(tap); tap=undefined; held.clear(); endVoice(); if(live)live.reset(); draw();
      status.textContent='';
    }
    async function update(){
      const [id,index]=[...held.entries()].at(-1) || [];
      const version=++token;
      clearStart();
      if(index===undefined){endVoice();if(live)live.off();draw();status.textContent='';return;}
      const midi=(Number(oct.value)+1)*12+index;
      let startingContext;
      try{
        beforeSound();
        startingContext=context ||= new AudioContext({latencyHint:'interactive'});
        if(context.state!=='running')status.textContent='Starting keyboard audio…';
        if(!await waitForAudio(startingContext) || version!==token || !partials)return;
        clearStart();
        if(startingContext.state!=='running')throw Error('Audio did not start.');
        if(allowExperiment && !live){
          try{
            status.textContent='Loading experimental keyboard…';
            const factory=await waitForLive(startingContext);
            if(!factory || version!==token || !partials)return;
            clearStart();
            live=factory(liveFailed);
          }catch(_){
            if(version!==token)return;
            clearStart();
            allowExperiment=false;
            closeLive();
          }
        }
        endVoice();
        if(live)live.note(partials,midi);
        else voice=connect(startingContext,partials,midi);
        draw(index);
        if(wantsExperiment)panel.setAttribute('data-keys-engine',live?'worklet':'compatibility');
        status.textContent=label(index)+(wantsExperiment && !live?' (compatibility audio)':'');
        if(id==='tap' && tap===undefined){
          tap=setTimeout(()=>{tap=undefined;release('tap');},260);
        }
      }catch(_){
        if(version!==token)return;
        stop();
        if(context && context===startingContext){
          const failed=context;
          closeLive();
          context=undefined;
          if(failed.state!=='closed')failed.close().catch(()=>{});
        }
        status.textContent='Could not start keyboard audio. Try again.';
      }
    }
    function release(id){
      if(!held.has(id))return;
      const wasLast=[...held.keys()].at(-1)===id;
      held.delete(id);
      if(wasLast)update();
    }
    keyboard.addEventListener('keydown',e=>{
      if(partials && e.key==='Escape'){stop();return;}
      const index=keys.indexOf(e.code);
      if(!partials || index<0 || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || e.isComposing)return;
      e.preventDefault();
      if(e.repeat || held.has(e.code))return;
      // A tap that never sounded must not start later after a physical key.
      if(tap===undefined)held.delete('tap');
      held.set(e.code,index);
      update();
    });
    window.addEventListener('keyup',e=>release(e.code));
    keyboard.addEventListener('focusout',e=>{if(!keyboard.contains(e.relatedTarget))stop();});
    window.addEventListener('blur',stop);
    window.addEventListener('pagehide',stop);
    document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
    oct.addEventListener('change',stop);
    panel.querySelector('[data-keys-stop]').addEventListener('click',stop);
    draw();
    return {
      set(data){
        stop();
        if(live)live.clear();
        partials=data;panel.hidden=!data;
        if(data && allowExperiment)preloadLive();
      },
      stop
    };
  }

  root.schmittKeys={readPartials,waveArrays,mount};
})(globalThis);
