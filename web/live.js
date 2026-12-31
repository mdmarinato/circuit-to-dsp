let liveSession, liveContext, liveNode;
let liveRequest = 0;
function stopLive() {
  liveRequest++;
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
async function toggleLive() {
  if (liveNode) return stopLive();
  const session = liveSession;
  if (!session) return;
  const request = ++liveRequest;
  pauseGeneratedSynth();
  referenceAudio.pause();
  stopComparison();
  try {
    liveContext ??= new AudioContext({sampleRate:48000});
    await liveContext.resume();
    if (request!==liveRequest || session!==liveSession || liveNode) return;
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
    if (request!==liveRequest || session!==liveSession) return;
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
  pen.strokeStyle='#39e783';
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
    // A fully steered tail can consume the collector supply before the output limiter.
    if (mode==='drive' && session.values[0]*session.values[4] >= 11000) {
      $('#live-status').textContent+=' Possible collector saturation on 12 V. Reduce load or tail current. This model assumes forward-active transistors.';
    }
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
  $('#live-mic-aux').hidden=mode==='player';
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
  $('#reference-download-vult').onclick=()=>downloadVult(model.source(session.values,session.probe),
    (model.sourceFile?.(session.probe)||model.file)+'.vult');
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
  $('#reference-status').textContent='Matched NPN pair · ±5 V amplifier limit';
  $('#reference-stimulus').textContent='110 Hz sine · 100 mV peak at the default setting';
  $('#reference-netlist').textContent=item.deck;
  $('#reference-download-netlist').onclick=()=>downloadVult(item.deck,'differential_drive.sp');
  activateReference(item.name,item.designer,item,'Matched forward-active pair. Equal emitter resistors reduce gain. The reference deck uses nominal settings.');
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
