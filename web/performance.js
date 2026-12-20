// The worklet and the offline fallback use the same 48 kHz engine.
globalThis.PerformanceEngine = (() => {
  const rate=48000, tau=2*Math.PI;
  const bass=[36,36,43,48,39,39,46,43,34,34,41,46,43,39,38,31];
  const lead=[72,79,82,87,75,82,86,91,70,77,82,89,79,82,86,77];
  const hz=key=>440*2**((key-69)/12);
  const clamp=x=>Math.max(-1,Math.min(1,x));

  // One clock drives the plucks, bass and all three drum voices.
  class Groove {
    constructor() {
      this.tick=-1;
      this.beat=1;
      this.phase=this.upper=this.env=this.pluck=0;
      this.kick=this.snare=this.hat=this.click=this.noise=0;
      this.kickPhase=this.snarePhase=0;
      this.seed=4217;
      this.pitch=110;
    }
    next(c,keys) {
      if (this.beat>=1) {
        this.beat-=1;
        this.tick=(this.tick+1)%32;
        const i=this.tick%16, n=this.tick>>1;
        if (!(i%2)) this.pitch=hz(bass[n]);
        this.melody=hz(lead[n]+(i%2?-12:0));
        this.pluck=i%4===0?.6:i%2===0?.4:.24;
        const four=c.drums==='house';
        if (four?i%4===0:[0,3,7,10,14].includes(i)) {
          this.kick=this.click=1;
          this.kickPhase=0;
        }
        if (i===4 || i===12 || (!four && i===15)) {
          this.snare=i===15?.32:1;
          this.snarePhase=0;
        }
        this.hat=i%4===2?1:i%2?.28:.57;
        this.hatDecay=four && i%4===2?.99977:.9985;
      }
      const amp=keys?c.velocity:((this.tick%2+this.beat)<1.44?.8:0);
      if (keys && c.velocity) this.pitch=Math.min(1760,Math.max(30,hz(c.key)));
      this.env+=(amp-this.env)*(amp>this.env?.012:.003);
      const dt=this.pitch/rate;
      let tone=studioTone('saw',this.phase,dt)*this.env;
      this.phase=(this.phase+dt)%1;
      if (!keys && c.part==='band') {
        tone=.68*tone+this.pluck*studioTone('square',this.upper,this.melody/rate);
        this.upper=(this.upper+this.melody/rate)%1;
      }
      this.pluck*=.99925;
      this.beat+=c.tempo/(15*rate);
      this.drum=0;
      if (c.drums!=='off' && !keys) {
        this.seed=(Math.imul(1664525,this.seed)+1013904223)>>>0;
        const noise=this.seed/2147483648-1;
        this.kickPhase+=tau*(49+120*this.click)/rate;
        this.snarePhase+=tau*183/rate;
        this.drum=(this.kick*.92*Math.sin(this.kickPhase)+this.click*.13*noise
          +this.snare*(.33*Math.sin(this.snarePhase)+noise*.58)
          +this.hat*(noise-this.noise)*.26)*c.drumLevel;
        this.kick*=.99963;
        this.click*=.996;
        this.snare*=.99945;
        this.hat*=this.hatDecay;
        this.noise=noise;
      }
      return c.part==='drums' && !keys?0:tone;
    }
  }

  // Emitter-degenerated, divider-biased NPN. Solve Vbe + Ie * Re + Ib * Rth = Vth.
  function commonEmitter() {
    const supply=9, collector=3900, emitter=1000, beta=150;
    const base=supply*22000/122000, series=100000*22000/122000;
    const resistance=emitter*(1+1/beta)+series/beta, thermal=.02586;
    const maxCurrent=(supply-.2)/(collector+emitter*(1+1/beta));
    function current(v) {
      let i=Math.min(maxCurrent, Math.max(1e-12,(v-.68)/resistance));
      for(let n=0;n<6;n++) {
        const residual=thermal*Math.log1p(i/1e-14)+i*resistance-v;
        i=Math.min(maxCurrent,Math.max(i*.1,i-residual/(thermal/(i+1e-14)+resistance)));
      }
      return i;
    }
    const idle=current(base);
    return u=>(idle-current(base+1.5*u))*collector/4;
  }
  function effect(name,side) {
    let v=0;
    if (name==='echo') {
      const delay=new Float32Array(side?16800:12000);
      let index=0;
      return x=>{
        const old=delay[index];
        delay[index]=x+.42*old;
        index=(index+1)%delay.length;
        return .8*x+.36*old;
      };
    }
    if (name==='lowpass') return x=>v+=.12*(x-v);
    if (name==='npn' || name==='opamp') {
      // Closed loop gain 6, 12 kHz pole, 0.1 V/us slew limit and ±3 V swing.
      const up=oversample2x(name==='npn'?commonEmitter():x=>{
        const target=3*clamp(2*x);
        v+=clamp((target-v)*(1-Math.exp(-tau*12000/96000))*96000/1e5)*1e5/96000;
        return v/3;
      });
      return x=>up.sample(x);
    }
    return x=>x;
  }

  // Match the seven-frame group delay of oversample2x on every other path.
  // Keep latency fixed even when a circuit changes during a take.
  function align() {
    const history=new Float64Array(7);
    let index=0;
    return sample=>{
      const delayed=history[index];
      history[index]=sample;
      index=(index+1)%history.length;
      return delayed;
    };
  }

  function channel(config,side) {
    let process;
    if (config.mode) {
      const model=liveModels[config.mode], state=model.init();
      process=(u,c)=>monitorVoltage(config,model.sample(state,u*config.amplitude,c.values,c.probe,config.rate));
    } else {
      const {C,N,M,Ainv,port}=structuredCopy(config);
      Ainv.port=port;
      const x=new Float64Array(M), rhs=new Float64Array(M);
      process=(u,c)=>solveSample(u,C,N,M,Ainv,config.probe??c.probe,x,rhs);
    }
    let current, slot1,slot2, first,second;
    const up=config.rate===96000?oversample2x(x=>process(x,current)):null;
    const delay=up?null:align();
    return (dry,c,wet,parallel,source,scope,index,fade=1)=>{
      current=c;
      if (first!==c.first) slot1=effect(first=c.first,side);
      if (second!==c.second) slot2=effect(second=c.second,side);
      const u=source*c.gain;
      const y=up?up.sample(u):delay(process(u,c));
      if (!side) scope[index]=y;
      const out=slot2(slot1(y));
      if (!Number.isFinite(out)) throw Error('The circuit became unstable.');
      return clamp(dry+(out*fade-dry)*wet+parallel);
    };
  }
  function structuredCopy(config) {
    // AudioWorkletGlobalScope does not expose structuredClone on all browsers.
    return {...config,C:config.C.map(part=>({...part})),Ainv:config.Ainv.slice()};
  }
  return class {
    constructor({config,channels,controls,mode,samples,reference}) {
      this.mode=mode;
      this.samples=samples;
      this.groove=new Groove();
      this.count=channels;
      this.dry=Array.from({length:channels},align);
      this.parallel=align();
      this.controls=controls;
      this.position=this.level=0;
      this.wet=controls.wet;
      // One continuous 10 ms window of source, A, B and recorded mix (left channel).
      this.scope=new Float32Array(480*4);
      this.cursor=0;
      this.blend=controls.listenB && reference?1:0;
      this.configure(config);
      if (reference) this.setReference(reference);
    }
    setReference(config) {
      const next=Array.from({length:this.count},(_,i)=>channel(config,i));
      // Keep at most two B paths running. Finish the current 5 ms crossfade
      // before moving to the latest selection, even across worklet blocks.
      if (this.previousB) {
        this.pendingB=next;
        return;
      }
      if (this.reference && this.blend>0) {
        this.previousB=this.reference;
        this.fadeB=0;
      }
      this.reference=next;
    }
    configure(config) {
      this.fade=this.voices?0:1;
      this.instrument=config.mode==='instrument';
      this.voices=Array.from({length:this.count},(_,i)=>channel(config,i));
    }
    render(input,output,pcm) {
      const c=this.controls, seq=this.mode==='riff', keys=this.mode==='keys', g=this.groove;
      for (let i=0;i<output[0].length;i++) {
        if (this.samples && this.position>=this.samples[0].length && c.loop) this.position=0;
        if (this.samples && this.position>=this.samples[0].length+rate) this.done=true;
        const melody=seq||keys?g.next(c,keys):0;
        const drum=seq && c.part!=='bass'?g.drum:0;
        const send=c.route==='send'?drum:0;
        const parallel=this.parallel(drum-send);
        if (this.instrument) {
          if (seq||keys) c.values[0]=g.pitch;
          c.values[1]=seq||keys?(c.part==='drums'&&seq?0:g.env):0;
          c.values[9]=seq||keys?(send?100:0):100;
        }
        const target=c.listenB && this.reference?1:0;
        this.blend+=Math.max(-1/480,Math.min(1/480,target-this.blend));
        const offset=this.cursor*4;
        this.wet+=(c.wet-this.wet)*.004;
        this.level+=(c.volume-this.level)*.004;
        if (this.fade<1) this.fade=Math.min(1,this.fade+1/240);
        for (let j=0;j<this.count;j++) {
          let u=melody+send;
          if (this.samples || this.mode==='line') {
            const source=this.samples||input, k=this.samples?this.position:i;
            u=source[j]?.[k]??source[0]?.[k]??0;
            if (this.count===1 && source.length===2) u=(u+(source[1][k]||0))*.5;
          }
          // Ribbon notes already excite the VCO. Route just the drum bus to AUX.
          const source=this.instrument && (keys||seq)?send:u;
          // Both circuits advance on the same input even when only one is heard.
          const dry=this.dry[j](u);
          const a=this.voices[j](dry,c,this.wet,parallel,source,this.scope,offset+1,this.fade);
          const old=this.previousB?.[j](dry,c,this.wet,parallel,u,this.scope,offset+2);
          let b=this.reference?this.reference[j](dry,c,this.wet,parallel,u,this.scope,offset+2):a;
          if (this.previousB) b=old+(b-old)*(this.fadeB+1)/240;
          const mixed=this.blend===1?b:a+(b-a)*this.blend;
          if (!j) {
            this.scope[offset]=dry;
            this.scope[offset+3]=mixed;
          }
          pcm[i*this.count+j]=mixed;
          output[j][i]=mixed*this.level;
        }
        if (this.previousB && ++this.fadeB===240) {
          this.previousB=this.pendingB?this.reference:null;
          if (this.pendingB) this.reference=this.pendingB;
          this.pendingB=null;
          this.fadeB=0;
        }
        // Looping a file rewinds its read head, never the display history.
        this.cursor=(this.cursor+1)%480;
        this.position++;
      }
    }
  };
})();
