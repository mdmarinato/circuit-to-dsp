// Live reference circuits use the same 48 kHz Vult kernels as the offline exports.
const driveBeta = [0,50,100,200,400];
const liveModels = {
  logic: {
    file: 'cgs26',
    title: 'Ideal analog minimum and maximum',
    probes: ['OR · maximum','NOR · inverted maximum','AND · minimum','NAND · inverted minimum'],
    controls: [['Input B','V',-10,10,.1,0],['Input C','V',-10,10,.1,-1]],
    init: () => null,
    sample: (_,input,[b,c],probe) => liveKernels.Cgs26_logic(input,b,c,probe),
    source([b,c],probe) {
      return liveSources.cgs26.replace('logic(input, 0.0, -1.0, 0.0)',
        'logic(input, '+[b,c,probe].map(v=>v.toFixed(1)).join(', ')+')');
    }
  },
  instrument: {
    file: 'monotron_delay',
    title: 'Monotron Delay · behavioral instrument',
    probes: ['Headphones · 2 × 32 Ω','Speaker · 8 Ω','VCO · TP11','LFO · TP10','IC4D mix','VCF audio',
      'PT2399 return','IC6A pin 7 · before C44','IC6A pin 1 · before C43',
      'Q12 · C18','Q13 · C19','PT2399 send · pin 15','PT2399 wet · pin 14',
      'F3 source · R67','Feedback · R58','Q11 bias shift','D1 / D2 clamp',
      'F1 source','F2 source','C4 rail drop','PT2399 clock · 10 MHz/V'],
    controls: [['Ribbon pitch','Hz',30,1760,1,220],['Ribbon gate',['Off','On'],0,1,1,1],
      ['LFO rate','Hz',.1,30,.1,2],['LFO intensity','oct',0,1,.01,.15],
      ['LFO waveform',['Triangle','Square'],0,1,1,0],['VCF cutoff','Hz',20,20000,10,1800],
      ['Delay time','ms',30,340,1,180],['Feedback','%',0,97,1,45],
      ['Output level','%',0,100,1,70],['Line input','%',0,100,1,0]],
    init: () => liveKernels.Monotron_delay_instrument_init(),
    sample(state,input,v,probe) {
      return liveKernels.Monotron_delay_instrument(state,input*v[9]/100,v[0],v[1],v[2],v[3],
        v[4],v[5],v[6]/1000,v[7]/100,v[8]/100,probe);
    },
    source(v,probe) {
      const args=[...v.slice(0,6),v[6]/1000,v[7]/100,v[8]/100,probe].map(x=>x.toFixed(4));
      return liveSources.monotron_delay.replace(/return instrument\(input, .*?\);/,
        'return instrument(input * '+(v[9]/100).toFixed(4)+', '+args.join(', ')+');');
    }
  },
  module: {
    file: 'bmc011_wave_animator',
    probes: ['OUT', 'LFO A', 'LFO B', 'LFO C', 'IN'],
    controls: ['A','B','C'].map((name,i)=>['Pot '+name, 'kΩ', 0, 1000, 1, [50,200,600][i]]),
    init: () => liveKernels.Bmc011_wave_animator_process_init(),
    sample(state, input, values, probe) {
      state.potA = values[0]*1000-50000;
      state.potB = values[1]*1000-200000;
      state.potC = values[2]*1000-600000;
      const phase = probe===1 ? state.phaseA : probe===2 ? state.phaseB+.23 : state.phaseC+.51;
      const output = liveKernels.Bmc011_wave_animator_process(state,input);
      if (probe===4) return input;
      return probe ? liveKernels.Bmc011_wave_animator_triangle(phase) : output;
    },
    source(values,probe=0) {
      const source=liveSources.bmc011_wave_animator.replace(/pot([ABC])( = resistance - | \+ )[0-9]+\.0/g,
        (_,letter,sign)=>'pot'+letter+sign+values['ABC'.indexOf(letter)]*1000+'.0');
      const expression=[null,'triangle(phaseA)','triangle(phaseB + 0.23)','triangle(phaseC + 0.51)','input'][probe];
      // Read the selected probe before advancing phase, as the live model does.
      return expression?source.replace(/val output = [^;]+;/,'val output = '+expression+';'):source;
    },
    sourceFile(probe) {
      const suffix=['','_lfo_a','_lfo_b','_lfo_c','_in'][probe]||'';
      return this.file+suffix;
    }
  },
  player: {
    file: 'falstad_oscillator',
    probes: ['Schmitt trigger', 'Buffered timing node'],
    controls: [['Timing R','kΩ',10,101,.5,100.5], ['C','nF',5,100,1,39]],
    init: () => liveKernels.Falstad_oscillator_oscillator_init(),
    sample(state, input, values, probe) {
      return liveKernels.Falstad_oscillator_oscillator(state,probe,values[0]*1000,values[1]*1e-9);
    },
    source(values) {
      return liveSources.falstad_oscillator.replace('100500.0, 39.0e-9', values[0]*1000+'.0, '+values[1]+'.0e-9');
    }
  },
  drive: {
    file: 'differential_drive',
    probes: ['OUT','Collector difference','Amplifier before RC','IN'],
    controls: [['R1 / R2','Ω',1000,10000,100,4700],['Gain','V/V',1,10,.1,2],['C1','nF',1,100,1,10],
      ['Temperature','°C',0,70,1,27],['Tail current','mA',.1,2,.1,1],
      ['Each emitter','Ω',0,470,10,0],['Current gain β',['Ideal','50','100','200','400'],0,4,1,0]],
    init: () => liveKernels.Differential_drive_transistor_init(),
    sample(state,input,values,probe,rate=48000) {
      const output = liveKernels.Differential_drive_transistor(state,input,values[0],values[1],values[2]*1e-9,
        probe,values[3],values[4],values[5],driveBeta[values[6]],rate);
      return probe===3 ? input : output;
    },
    source(values,probe=0) {
      const [load,gain,cap,temp,tail,re,beta]=values;
      return liveSources.differential_drive
        .replace('4700.0, 2.0, 10.0e-9, 0.0',load+'.0, '+gain.toFixed(1)+', '+cap+'.0e-9, '+probe+'.0')
        .replace('27.0, 1.0, 0.0, 0.0, samplerate()',
          [temp,tail,re,driveBeta[beta]].map(n=>n.toFixed(1)).join(', ')+', samplerate()');
    }
  }
};
function monitorVoltage(session, voltage) {
  if (session.mode==='instrument') return voltage/2;
  return session.mode==='player' ? (voltage-2.5)/3 : voltage/(session.mode==='drive'?10:11);
}
// Two 15-tap half-band FIRs, implemented as their even and odd phases.
// The combined group delay is seven input samples, also applied to the dry path.
function oversample2x(process) {
  const a=new Float64Array(8), b=new Float64Array(8), c=new Float64Array(8);
  function half(x,i) {
    return .30609409*(x[(i+3)&7]+x[(i+4)&7])-.068669*(x[(i+2)&7]+x[(i+5)&7])
      +.01624009*(x[(i+1)&7]+x[(i+6)&7])-.00366518*(x[i]+x[(i+7)&7]);
  }
  let i=0;
  return {
    dry:0,
    sample(u) {
      i=(i+7)&7;
      a[i]=u;
      this.dry=a[(i+7)&7];
      b[i]=process(2*half(a,i));
      c[i]=process(a[(i+3)&7]);
      return half(b,i)+.5*c[(i+4)&7];
    }
  };
}

// PolyBLEP smooths each discontinuity over one sample on either side.
function polyBlep(phase, dt) {
  if (phase < dt) return -((phase / dt - 1) ** 2);
  if (phase > 1 - dt) return ((phase - 1) / dt + 1) ** 2;
  return 0;
}
function stimulusMetadata(wave) {
  if (wave === 'triangle') return {method:'odd-harmonic additive triangle',harmonic_ceiling:31,nyquist_exclusion:true};
  if (wave === 'multitone') return {harmonics:[1,2,3],relative_amplitudes:[1,.5,.25],nyquist_exclusion:true};
  return wave === 'saw' || wave === 'square' ? {edge_smoothing:'PolyBLEP'} : {};
}
function studioTone(wave, phase, dt) {
  if (wave === 'triangle') {
    let signal=0,scale=0;
    for (let h=1;h<=31 && h*dt<.5;h+=2) {
      const a=1/(h*h);
      signal-=a*Math.cos(2*Math.PI*h*phase);scale+=a;
    }
    return scale?signal/scale:0;
  }
  if (wave === 'multitone') {
    let signal=0,scale=0;
    for (const [h,a] of [[1,1],[2,.5],[3,.25]]) {
      if (h*dt>=.5) continue;
      signal+=a*Math.sin(2*Math.PI*h*phase);scale+=a;
    }
    return scale?signal/scale:0;
  }
  if (wave === 'saw') return 2*phase - 1 - polyBlep(phase, dt);
  if (wave === 'square') return (phase < .5 ? 1 : -1)
    + polyBlep(phase, dt) - polyBlep((phase + .5) % 1, dt);
  return Math.sin(2*Math.PI*phase);
}
// Bounded, deterministic diagnostic input, not a recording or a musical work.
// The 48 kHz samples are created locally and use the same playback engine.
function testInputSamples(kind, sampleRate=48000) {
  if (sampleRate!==48000 || !['sine','multitone','sweep','impulse','noise'].includes(kind))
    throw Error('Unsupported test signal or sample rate.');
  const frames=2*sampleRate, output=new Float32Array(frames);
  let seed=41;
  const fadeFrames=480;
  for (let i=0;i<frames;i++) {
    const t=i/sampleRate;
    let v;
    if (kind==='sine') v=Math.sin(2*Math.PI*1000*t);
    else if (kind==='multitone') v=(Math.sin(2*Math.PI*125*t)+Math.sin(2*Math.PI*1000*t)+Math.sin(2*Math.PI*8000*t))/3;
    else if (kind==='sweep') {
      const k=Math.log(1000)/2;
      v=Math.sin(2*Math.PI*20*Math.expm1(k*t)/k);
    } else if (kind==='impulse') v=i%sampleRate===2400 || i%sampleRate===26400?1:0;
    else v=(seed=Math.imul(seed,1664525)+1013904223|0)/2147483648;
    const edge=Math.min(1,i/fadeFrames,(frames-1-i)/fadeFrames);
    output[i]=.25*v*(kind==='sine'||kind==='multitone'?1:edge);
  }
  return output;
}
function solvePort({a,b,z,resistance,terms},x,M){
  const drive=(x[a-1]||0)-(x[b-1]||0);
  let lo=Math.min(0,drive),hi=Math.max(0,drive);
  for(let j=0;j<36;j++){
    const voltage=(lo+hi)/2;
    let current=0;
    for(const term of terms)current+=term.scale*Math.expm1(term.exponent*voltage);
    if(voltage+resistance*current<drive)lo=voltage;
    else hi=voltage;
  }
  const correction=((lo+hi)/2-drive)/resistance;
  for(let i=0;i<M;i++)x[i]+=z[i]*correction;
}
function solveSample(u,C,N,M,Ainv,probe,x,R_){
  R_.fill(0);R_[N]=u;for(const c of C)if(c.h!==undefined){const h=c.h*(c.k=='C'?1:-1);if(c.a)R_[c.a-1]+=h;if(c.b)R_[c.b-1]-=h}
  for(let i=0;i<M;i++){const r=Ainv[i];let q=0;for(let j=0;j<M;j++)q+=r[j]*R_[j];x[i]=q}
  if(Ainv.port){
    solvePort(Ainv.port,x,M);
    for(const c of C)if(c.k==='D')c.vd=(x[c.a-1]||0)-(x[c.b-1]||0);
  }
  for(const c of C)if(c.g){const vd=(c.a?x[c.a-1]:0)-(c.b?x[c.b-1]:0);c.vd=vd;if(c.k=='R')c.i=vd*c.g;else if(c.k=='C'){c.i=c.g*vd-c.h;c.h=2*c.g*vd-c.h}else{c.i=c.g*vd+c.h;c.h=2*c.g*vd+c.h}}
  return x[probe-1];
}

Object.assign(globalThis,{liveModels,monitorVoltage,oversample2x,studioTone,testInputSamples,solveSample});
