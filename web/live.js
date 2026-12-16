// Live reference circuits use the same 48 kHz Vult kernels as the offline exports.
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
      'F3 source · R67','Feedback · R58','Q11 bias shift','D1 / D2 clamp'],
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
    source(values) {
      return liveSources.bmc011_wave_animator.replace(/pot([ABC])( = resistance - | \+ )[0-9]+\.0/g,
        (_,letter,sign)=>'pot'+letter+sign+values['ABC'.indexOf(letter)]*1000+'.0');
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
      ['Temperature','°C',0,70,1,27],['Tail current','mA',.1,2,.1,1]],
    init: () => liveKernels.Differential_drive_stage_init(),
    sample(state,input,values,probe,rate=48000) {
      const output = liveKernels.Differential_drive_stage(state,input,values[0],values[1],values[2]*1e-9,
        probe,values[3],values[4],rate);
      return probe===3 ? input : output;
    },
    source(values) {
      return liveSources.differential_drive.replace('4700.0, 2.0, 10.0e-9',
        values[0]+'.0, '+values[1].toFixed(1)+', '+values[2]+'.0e-9').replace('27.0, 1.0, samplerate()',
        values[3].toFixed(1)+', '+values[4].toFixed(1)+', samplerate()');
    }
  }
};
let liveSession, liveContext, liveNode;
function stopLive() {
  if (liveNode) {
    liveNode.disconnect();
    liveNode.onaudioprocess = null;
    liveNode = null;
  }
  if (liveSession) setListenState(false);
}
function makeVoice(session) {
  const state = session.model.init();
  let phase = 0;
  return () => {
    const dt = session.pitch / 48000;
    const tone = studioTone(session.wave, phase, dt);
    phase = (phase + dt) % 1;
    return session.model.sample(state,tone*session.amplitude,session.values,session.probe);
  };
}
function monitorVoltage(session, voltage) {
  if (session.mode==='instrument') return voltage/2;
  return session.mode==='player' ? (voltage-2.5)/3 : voltage/(session.mode==='drive'?10:11);
}
async function toggleLive() {
  if (liveNode) return stopLive();
  const session = liveSession;
  if (!session) return;
  referenceAudio.pause();
  stopComparison();
  try {
    liveContext ??= new AudioContext({sampleRate:48000});
    await liveContext.resume();
    if (session!==liveSession || liveNode) return;
    const next = makeVoice(session);
    liveNode = liveContext.createScriptProcessor(1024,0,1);
    liveNode.onaudioprocess = event => {
      const output = event.outputBuffer.getChannelData(0);
      for (let i=0;i<output.length;i++) {
        const voltage = next();
        session.trace[i] = voltage;
        output[i] = monitorVoltage(session,voltage)*session.volume;
      }
      drawLiveTrace(session.trace);
    };
    liveNode.connect(liveContext.destination);
    setListenState(true);
  } catch(error) {
    stopLive();
    $('#msg').textContent='Could not start live playback. '+error.message;
  }
}
function drawLiveTrace(samples) {
  const canvas = $('#live-trace'), pen = canvas.getContext('2d');
  const peak = maxAbs(samples);
  $('#live-meter').textContent = rms(samples).toFixed(3)+' V RMS · '+peak.toFixed(3)+' V peak · 48 kHz';
  pen.clearRect(0,0,canvas.width,canvas.height);
  pen.beginPath();
  for (let i=0;i<samples.length;i++) pen.lineTo(i,70-64*samples[i]/Math.max(.001,peak));
  pen.strokeStyle='#53dfc5';
  pen.lineWidth=2;
  pen.stroke();
}
function configureLive(mode) {
  stopLive();
  $('#live-recording').value='';
  $('#live-offset').value=0;
  $('#live-scale').value=1;
  const model = liveModels[mode];
  const session = liveSession = {mode,model,probe:0,volume:.35,pitch:110,wave:'sine',
    amplitude:mode==='drive' ? .1 : 3, values:model.controls.map(row=>row[5]),trace:new Float32Array(1024)};
  const controls = $('#live-controls');
  controls.replaceChildren();
  const probe = $('#osc-output');
  probe.replaceChildren(...model.probes.map(name=>new Option(name)));
  const refresh = () => {
    clearLiveCapture();
    $('#reference-source').textContent=model.source(session.values,session.probe);
    const edited = model.controls.some((row,i)=>row[5]!==session.values[i]);
    $('#live-status').textContent = edited ? 'Edited settings · validation and reference files use nominal values.' : '';
    if (!liveNode) {
      const next = makeVoice(session);
      session.trace.set(Float32Array.from({length:1024},next));
      drawLiveTrace(session.trace);
    }
  };
  function slider([name,unit,min,max,step,value],change) {
    if (Array.isArray(unit)) {
      const label=document.createElement('label'), select=document.createElement('select');
      select.setAttribute('aria-label',name);
      select.replaceChildren(...unit.map((text,i)=>new Option(text,i,i===value,i===value)));
      select.onchange=()=>{change(Number(select.value));refresh();};
      label.append(name+' ',select);
      controls.append(label);
      return;
    }
    const label=document.createElement('label'), input=document.createElement('input'), readout=document.createElement('output');
    input.type='range';
    Object.assign(input,{min,max,step,value});
    input.defaultValue=value;
    input.setAttribute('aria-label',name);
    input.oninput=()=>{
      readout.textContent=input.value+' '+unit;
      change(input.valueAsNumber);
      refresh();
    };
    readout.textContent=value+' '+unit;
    label.append(name+' ',readout,input);
    controls.append(label);
  }
  model.controls.forEach((row,i)=>slider(row,value=>session.values[i]=value));
  $('#live-wave').parentElement.hidden=mode==='player';
  $('#live-wave').value='sine';
  $('#live-wave').onchange=()=>{session.wave=$('#live-wave').value;refresh();};
  if (mode!=='player') slider(['Input pitch','Hz',20,2000,1,110],value=>session.pitch=value);
  slider(['Monitor volume','%',0,100,1,35],value=>session.volume=value/100);
  probe.onchange=()=>{session.probe=probe.selectedIndex;refresh();};
  $('#live-reset').onclick=()=>{
    for (const select of controls.querySelectorAll('select')) {
      select.selectedIndex=Array.from(select.options).findIndex(o=>o.defaultSelected);
      select.onchange();
    }
    for (const input of controls.querySelectorAll('input')) {
      input.value=input.defaultValue;
      input.oninput();
    }
    $('#live-wave').value='sine';
    session.wave='sine';
    probe.selectedIndex=0;
    probe.onchange();
  };
  $('#reference-download-vult').onclick=()=>downloadVult(model.source(session.values,session.probe),model.file+'.vult');
  $('#live-wav').onclick=()=>{
    const next=makeVoice(session);
    const audio=Float32Array.from({length:4*48000},()=>monitorVoltage(session,next()));
    downloadBlob(monoWav(audio),model.file+'-probe.wav');
  };
  refresh();
}
function openCatalogModel(item, match) {
  clearReferenceResult();
  showReferenceCard(null);
  const korg=item.mode==='instrument';
  const scope=korg
    ? 'Ribbon and LFO → VCO → IC4D mix → VCF → headphones and speaker. PT2399 returns to IC4D. The filter and delay use reviewed schematic connections and approximate device models.'
    : 'Ken Stone CGS26 v1.2 · A is the input signal. B and C are control voltages. Both banks share the inputs. Unity span, ideal selection, no optional mixer.';
  $('#reference-status').textContent=match || 'Behavioral model · hardware comparison pending.';
  if (match && !korg) {
    const source=document.createElement('a');
    source.href=item.source_asset;
    source.target='_blank';
    source.rel='noopener';
    source.textContent='Compare with the published schematic';
    $('#reference-status').append(' ',source);
  }
  $('#reference-stimulus').textContent='Vult export uses the selected probe and controls.';
  activateReference(item.name,item.designer,item,scope);
  $('#audit').hidden=!korg || !hostedStudio;
  $('#monotron-emulator').hidden=!korg;
  $('#branch-mode').hidden=!korg;
}
function openDrive(item) {
  clearReferenceResult();
  showReferenceCard(null);
  $('#reference-status').textContent='Matched NPN pair · 1 mA tail · ±5 V amplifier limit';
  $('#reference-stimulus').textContent='110 Hz sine · 100 mV peak at the default setting';
  $('#reference-netlist').textContent=item.deck;
  $('#reference-download-netlist').onclick=()=>downloadVult(item.deck,'differential_drive.sp');
  activateReference(item.name,item.designer,item,'Finite gain, output limiting and a one-pole load at 27 °C.');
}

// Compare the selected voltage probe before the playback gain or DC removal.
let captureRevision = 0;
function clearLiveCapture() {
  captureRevision++;
  $('#live-comparison').textContent='';
  $('#live-report').hidden=true;
  $('#live-report').onclick=null;
}
async function compareLiveCapture() {
  clearLiveCapture();
  const token=captureRevision;
  const session=liveSession;
  const file=$('#live-recording').files[0];
  if (!file || !session) return;
  const scale=$('#live-scale').valueAsNumber;
  const offset=$('#live-offset').valueAsNumber;
  const status=$('#live-comparison');
  try {
    const measured=await hardware(file,offset,scale);
    if (token!==captureRevision || liveSession!==session) return;
    const next=makeVoice(session);
    const predicted=Float64Array.from({length:measured.length},next);
    const error=predicted.map((voltage,i)=>voltage-measured[i]);
    if (!error.every(Number.isFinite)) throw Error('Invalid voltage samples.');
    const report={
      circuit:$('#current').textContent, probe:session.model.probes[session.probe],
      settings:session.model.controls.map(([name,unit],i)=>({name,unit,value:session.values[i]})),
      input:session.mode==='player'?null:{wave:session.wave,...stimulusMetadata(session.wave),frequency_hz:session.pitch,peak_v:session.amplitude},
      sample_rate_hz:48000, samples:error.length, delay_samples:offset, volts_per_full_scale:scale,
      file:file.name, rms_error_v:rms(error), peak_error_v:maxAbs(error),
      dc_error_v:error.reduce((sum,v)=>sum+v,0)/error.length, status:'review'
    };
    status.textContent='RMS error '+report.rms_error_v.toPrecision(4)+' V · peak '+report.peak_error_v.toPrecision(4)+' V. Verify phase and calibration.';
    $('#live-report').hidden=false;
    $('#live-report').onclick=()=>exportJSON(report,'probe-comparison.json');
  } catch(error) {
    if(token===captureRevision)status.textContent=error.message;
  }
}
for (const id of ['live-recording','live-scale','live-offset']) {
  $('#'+id).oninput=clearLiveCapture;
  $('#'+id).onchange=compareLiveCapture;
}
$('#live-compare').onclick=compareLiveCapture;
