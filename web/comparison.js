// Re-render both sides from zero state with the same deterministic 48 kHz stimulus.
const modes = {
  io:['Input','Output','Hear how the circuit changes the selected input at OUT.'],
  edit:['Original','Modified','Compare the loaded component values with your edits at OUT.'],
  vult:['Simulation','Compiled Vult','Both models receive the same input at 48 kHz. Listen for differences at OUT.'],
  spice:['ngspice','Compiled Vult','Five steady-state tones reconstructed from AC gain and phase at bilinear-mapped frequencies.'],
  hardware:['Recorded output','Compiled Vult','Compare a physical recording with the digital output. Alignment and calibration require review.'],
  runs:['Earlier run','Later run','Replay both saved netlists with the saved probe and stimulus at 48 kHz.']
};
let comparisonToken = 0, playbackRequest = 0, comparisonAudio, pair, playback, selectedRuns;
const modePicker = $('#mode');
const trackButtons = [...document.querySelectorAll('[data-track]')];
function stopComparison() {
  playbackRequest++;
  playback?.sources.forEach(node=>node.stop());
  playback = null;
  $('#stop').disabled = true;
  trackButtons.forEach(button=>button.setAttribute('aria-pressed','false'));
}
function comparisonReady() {
  // Saved runs already contain both netlists and do not use the live editor.
  return modePicker.value==='runs' ? selectedRuns?.length===2 : circuitReady && !dirty && !!NI.out;
}
function clearPair() {
  comparisonToken++;
  stopComparison();
  pair = comparisonEvidence = null;
  $('#save-comparison').hidden=true;
  $('#comparison-result').textContent = '';
  $('#prepare').disabled = !comparisonReady();
  trackButtons.forEach(button=>button.disabled=true);
  for (const side of ['a','b']) $('#trace-'+side).getContext('2d').clearRect(0,0,600,90);
  renderGates();
}
function resetComparison() {
  $('#recording').value = '';
  $('#setup').value = '';
  $('#offset').value = 0;
  $('#calibration').value = 1;
  selectedRuns = null;
  modePicker.querySelector('[value=runs]').disabled = true;
  modePicker.value = 'io';
  clearPair();
}
function configureComparison() {
  const canCompile = hostedStudio && !!NI.out && C.filter(isPot).length<=1;
  const available = {io:!!NI.out, spice:canCompile && !!matched?.ac, edit:!!NI.out && C.some(c=>c.v!==c.v0),
    runs:!!selectedRuns, vult:canCompile, hardware:canCompile};
  for (const option of modePicker.options) option.disabled = available[option.value]===false;
  if (modePicker.selectedOptions[0].disabled) modePicker.value = 'io';
  describeMode();
}
function describeMode() {
  clearPair();
  const mode = modePicker.value;
  const [a,b,info] = modes[mode];
  $('#label-a').textContent = 'A · '+a;
  $('#label-b').textContent = 'B · '+b;
  $('#explain').textContent = info;
  if (!NI.out && mode!=='runs') {
    $('#prepare').disabled = true;
    $('#explain').textContent = 'Name the output node OUT in Netlist to compare audio.';
  }
  $('#hardware').hidden = mode!=='hardware';
  if (mode==='runs') {
    $('#label-a').textContent += ' #'+selectedRuns[0].id;
    $('#label-b').textContent += ' #'+selectedRuns[1].id;
  }
}
modePicker.onchange = describeMode;
for (const id of ['recording','setup','offset','calibration']) $('#'+id).oninput = clearPair;
function stimulus(wave=$('#wave').value, hz=pitchHz()) {
  let seed = 41;
  return Float64Array.from({length:studioRate*2}, (_,i)=>{
    const phase = i*hz/studioRate%1;
    const v = wave==='noise' ? (seed=Math.imul(seed,1664525)+1013904223|0)/2147483648
      : studioTone(wave, phase, hz/studioRate);
    return Math.round(v*8192)/32768;
  });
}
function rms(signal) {
  return Math.sqrt(signal.reduce((sum,v)=>sum+v*v,0)/signal.length);
}
function maxAbs(signal) {
  return signal.reduce((max,v)=>Math.max(max,Math.abs(v)),0);
}
function tones(points) {
  const audio = new Float64Array(studioRate*2);
  for (const {hz, db, phase} of points) {
    const scale = .1 * 10**(db/20);
    for(let i=0;i<audio.length;i++)
      audio[i] += scale*Math.sin(2*Math.PI*hz*i/studioRate+phase*Math.PI/180);
  }
  return audio;
}
function monoWav(values) { return pcmWav(values,1,studioRate); }
function pcmWav(values,channels,rate) {
  const bytes = new ArrayBuffer(44+2*values.length), view = new DataView(bytes);
  for (const [offset,tag] of [[0,'RIFF'],[8,'WAVEfmt '],[36,'data']])
    new Uint8Array(bytes,offset,tag.length).set(new TextEncoder().encode(tag));
  for (const [pos,num] of [[4,bytes.byteLength-8],[16,16],[24,rate],[28,rate*channels*2],[40,2*values.length]])
    view.setUint32(pos,num,true);
  for (const [pos,num] of [[20,1],[22,channels],[32,2*channels],[34,16]]) view.setUint16(pos,num,true);
  values.forEach((v,i)=>view.setInt16(44+i*2,Math.max(-32768,Math.min(32767,Math.round(v*32768))),true));
  return new Blob([bytes],{type:'audio/wav'});
}
$('#stimulus').onclick = () => downloadBlob(monoWav(stimulus()),'stimulus-48k.wav');
async function hardware(file, offset, ratio=$('#calibration').valueAsNumber) {
  if (!file || file.size>24*1024*1024) throw Error('Select a mono WAV up to 24 MB.');
  const bytes = await file.arrayBuffer();
  const view = new DataView(bytes);
  // RIFF audio may include metadata or padding chunks before the format.
  const invalid = () => Error('Invalid WAV chunk layout.');
  if (bytes.byteLength<44 || view.getUint32(0)!==0x52494646 || view.getUint32(8)!==0x57415645)
    throw invalid();
  const end = 8 + view.getUint32(4,true);
  if (end!==bytes.byteLength) throw invalid();
  let blockAlign = 0, hasData = false;
  for (let start=12; start<end;) {
    if (end-start<8) throw invalid();
    const tag = view.getUint32(start), size = view.getUint32(start+4,true);
    const body = start+8, next = body+size+(size%2);
    if (next>end) throw invalid();
    if (tag===0x666d7420) { // fmt
      if (blockAlign || size<16) throw invalid();
      if (view.getUint16(body+2,true)!==1 || view.getUint32(body+4,true)!==studioRate)
        throw Error('Use a mono 48 kHz WAV.');
      blockAlign = view.getUint16(body+12,true);
      if (!blockAlign) throw invalid();
      const format = view.getUint16(body,true), bits = view.getUint16(body+14,true);
      if ((format===1 || format===3 || format===0xfffe) &&
          (blockAlign!==Math.ceil(bits/8) || view.getUint32(body+8,true)!==studioRate*blockAlign))
        throw invalid();
    } else if (tag===0x64617461) { // data
      if (hasData || !blockAlign || !size || size%blockAlign) throw invalid();
      hasData = true;
    }
    start = next;
  }
  if (!hasData) throw invalid();
  const context = new OfflineAudioContext(1,1,studioRate);
  const decoded = await context.decodeAudioData(bytes);
  if (decoded.numberOfChannels!==1) throw Error('Use a mono 48 kHz WAV.');
  if (!Number.isInteger(offset) || offset<0 || offset+2*studioRate>decoded.length)
    throw Error('Keep at least two seconds after the delay.');
  if (!Number.isFinite(ratio) || ratio<=0) throw Error('Enter a positive calibration ratio.');
  return decoded.getChannelData(0).slice(offset,offset+2*studioRate).map(v=>v*ratio);
}
async function prepareSignals(mode,token,runPair) {
  if (mode==='runs') {
    const {wave,frequency_hz} = runPair[0].stimulus;
    const signal = stimulus(wave,frequency_hz);
    return runPair.map(run=>simulate(run.netlist,signal,run.probe));
  }
  const net = currentNetlist(), input = stimulus();
  if (mode==='io') return [input,simulate(net,input)];
  if (mode==='edit') return [simulate($('#net').value,input), simulate(net,input)];
  const model = await compileActive(token);
  if (token!==revision) throw Error('Circuit changed.');
  if (mode==='spice') {
    const output = model.render(impulse);
    const points = matched.ac.map(([hz,,db,phase])=>({hz,db,phase}));
    return [tones(points),tones(points.map(p=>spectrum(output,p.hz)))];
  }
  const a = mode==='hardware' ? await hardware($('#recording').files[0],$('#offset').valueAsNumber) : simulate(net,input);
  return [a,model.render(input)];
}
function drawSignals() {
  const [a,b] = pair;
  const gain = $('#match').checked && rms(b)>1e-12 && rms(a)>1e-12 ? rms(a)/rms(b) : 1;
  const scaled = b.map(v=>v*gain);
  const scale = Math.max(maxAbs(a),maxAbs(scaled),1e-9);
  [a,scaled].forEach((signal,index)=>{
    const g = $(index?'#trace-b':'#trace-a').getContext('2d');
    g.clearRect(0,0,600,90);
    g.beginPath();
    g.strokeStyle = index?'#39e783':'#c4adff';
    g.lineWidth = 2;
    for(let i=0;i<600;i++) g.lineTo(i,45-signal[4800+i*2]*42/scale);
    g.stroke();
  });
  comparisonEvidence.playback_gain_b = gain;
  $('#comparison-result').textContent = 'Peak error '+comparisonEvidence.peak_error.toPrecision(4)+
    ' · RMS difference '+
    comparisonEvidence.difference_rms.toPrecision(4)+' · B playback gain ×'+gain.toFixed(3)+
    (comparisonEvidence.mode==='hardware'?' · Recording scaled to input full scale. Review alignment before interpreting differences.':'');
  return [a, scaled, a.map((v,i)=>v-scaled[i])];
}
$('#match').onchange=()=>{stopComparison();if(pair)drawSignals();};
$('#prepare').onclick=async()=>{
  if (!comparisonReady()) return;
  clearPair();
  const token=comparisonToken, mode=modePicker.value;
  const runPair=mode==='runs' ? selectedRuns : null;
  $('#prepare').disabled=true;
  $('#comparison-result').textContent='Rendering two seconds at 48 kHz…';
  try {
    const signals=await prepareSignals(mode,revision,runPair);
    if(token!==comparisonToken)return;
    if (!signals.every(s=>s.every(Number.isFinite))) throw Error('Audio contains invalid samples.');
    const [a,b]=signals;
    pair=signals;
    const residual = a.map((v,i)=>v-b[i]);
    comparisonEvidence={mode,sample_rate_hz:studioRate,samples:a.length,rms_a:rms(a),rms_b:rms(b),
      difference_rms:rms(residual),peak_error:maxAbs(residual),
      dc_error:residual.reduce((sum,v)=>sum+v,0)/residual.length,
      circuit:runPair ? runPair[0].circuit : $('#current').textContent,
      netlist:runPair ? runPair[0].netlist : currentNetlist(),
      stimulus:runPair?runPair[0].stimulus:mode==='spice'?matched.ac.map(row=>row[0]):
        {wave:$('#wave').value,...stimulusMetadata($('#wave').value),frequency_hz:pitchHz(),peak_scale:.25,noise_seed:41}};
    if(mode==='hardware')Object.assign(comparisonEvidence,{file:$('#recording').files[0].name,
      output_to_input_scale:$('#calibration').valueAsNumber,delay_samples:$('#offset').valueAsNumber,setup:$('#setup').value,status:'review'});
    if(runPair) {
      comparisonEvidence.run_ids=runPair.map(run=>run.id);
      comparisonEvidence.run_snapshots=runPair.map(({id,circuit,netlist,probe,sample_rate_hz})=>
        ({id,circuit,netlist,probe,sample_rate_hz}));
    }
    drawSignals();
    $('#save-comparison').hidden=false;
    renderGates();
    trackButtons.forEach(button=>button.disabled=false);
  } catch(error) {
    if(token===comparisonToken)$('#comparison-result').textContent=error.message;
  } finally {
    if(token===comparisonToken)$('#prepare').disabled=!comparisonReady();
  }
};
$('#save-comparison').onclick=()=>{
  if(comparisonEvidence)exportJSON(comparisonEvidence,'circuit-comparison.json');
};
$('#recording').onchange=()=>{
  if(modePicker.value==='hardware' && $('#recording').files.length)$('#prepare').click();
};
$('#stop').onclick=stopComparison;
for (const button of trackButtons) button.onclick=async()=>{
  if (!pair) return;
  window.music?.stop();
  if(typeof pauseGeneratedSynth==='function')pauseGeneratedSynth();
  stopProbeListening();
  const token=comparisonToken, request=++playbackRequest;
  comparisonAudio ??= new AudioContext();
  await comparisonAudio.resume();
  if(token!==comparisonToken || request!==playbackRequest)return;
  if(!playback) {
    const channels=drawSignals();
    const level=.35/Math.max(.35,...channels.map(maxAbs));
    const gains=[];
    const sources=channels.map(signal=>{
      const node=comparisonAudio.createBufferSource();
      node.buffer=comparisonAudio.createBuffer(1,signal.length,studioRate);
      node.buffer.copyToChannel(Float32Array.from(signal),0);
      node.loop=true;
      const gain=comparisonAudio.createGain();
      gain.gain.value=0;
      node.connect(gain).connect(comparisonAudio.destination);
      gains.push(gain);
      return node;
    });
    const start=comparisonAudio.currentTime+.025;
    sources.forEach(node=>node.start(start));
    playback={sources,gains,level};
  }
  playback.gains.forEach((gain,i)=>gain.gain.setTargetAtTime(i===Number(button.dataset.track)?playback.level:0,comparisonAudio.currentTime,.005));
  trackButtons.forEach(item=>item.setAttribute('aria-pressed',String(item===button)));
  $('#stop').disabled=false;
};
$('#compare-runs').onclick=()=>{
  const nextRuns=[...document.querySelectorAll('#runs input:checked')].map(input=>runs[Number(input.value)-1]).reverse();
  if(nextRuns.length!==2)return;
  const [a,b]=nextRuns;
  const differences=[
    a.probe!==b.probe && 'probe',
    a.sample_rate_hz!==b.sample_rate_hz && 'sample rate',
    JSON.stringify(a.stimulus)!==JSON.stringify(b.stimulus) && 'input settings'
  ].filter(Boolean);
  const status=$('#history-comparison-status');
  if(differences.length) {
    status.textContent='Runs #'+a.id+' and #'+b.id+' differ in: '+differences.join(', ')+
      '. Select runs with matching settings.'+(pair?' The previous A/B is still available.':'');
    return;
  }
  status.textContent='';
  selectedRuns=nextRuns;
  modePicker.querySelector('[value=runs]').disabled=false;
  modePicker.value='runs';
  $('#compare-tab').click();
  describeMode();
  $('#prepare').click();
};
