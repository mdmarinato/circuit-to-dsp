// The library contains data only. Playback and validation capabilities are separate.
const categories = ['All', ...new Set(library.map(item => item.category).sort())];
const filterOrder = ['rc-low-pass','rc-high-pass','rc-ladder','variable-rc','rlc-low-pass','rlc-band-pass','rlc-high-pass','sallen-key'];
const position = item => filterOrder.includes(item.id) ? filterOrder.indexOf(item.id) : filterOrder.length;
let category = 'All';
const studioRate = 48000;
const atlasMarks = {
  Effects: 'M2 12h3l3-7 4 14 3-7h7',
  Filters: 'M2 6h7c6 0 4 12 11 12h2',
  Oscillators: 'M2 12c4-11 6-11 10 0s6 11 10 0',
  'Wave shaping': 'M2 18h4l7-12h9'
};
function circuitMark(group) {
  const ns = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(ns,'svg');
  svg.setAttribute('viewBox','0 0 24 24');
  svg.setAttribute('aria-hidden','true');
  svg.setAttribute('focusable','false');
  svg.classList.add('circuit-mark');
  const path = document.createElementNS(ns,'path');
  path.setAttribute('d',atlasMarks[group] || 'M2 12h20');
  svg.append(path);
  return svg;
}
function circuitSummary(item) {
  if (!hostedStudio && item.mode === 'module') return 'Requires local service · partial source reference';
  if (item.source_completeness === 'source_graph_verified') {
    if (item.status === 'validated') return 'Source graph and validation gates passed';
    return item.complete_source_kind === 'authored-ideal' ? 'Complete authored ideal schematic · hardware unmeasured' : item.complete_source_kind === 'authored-text' ? 'Complete authored ideal text definition · hardware unmeasured' : 'Complete source graph · hardware unmeasured';
  }
  if (item.source_completeness === 'partial') return 'Partial source reference · hardware unmeasured';
  if (item.scope_note) return item.scope_note + ' · completeness unassessed';
  const description = {
    module:'Nominal module model', instrument:'Behavioral instrument',
    logic:'Analog logic model', player:'Oscillator reference', drive:'Amplifier model'
  }[item.mode] || (item.ac ? 'AC reference' : item.dc ? 'DC reference' : 'Circuit simulation');
  return description + ' · completeness unassessed';
}
let revision = 0, measurementTimer, analysis, validation, compiled, matched, comparisonEvidence;
function renderLibrary() {
  const query = $('#search').value.trim().toLowerCase();
  const completeOnly = $('#complete-source-only').checked;
  const entries = $('#entries');
  entries.scrollTop=0;
  entries.replaceChildren();
  for (const group of categories.slice(1)) {
    if (category !== 'All' && group !== category) continue;
    const results = library.filter(item => item.category === group &&
      (!completeOnly || item.source_completeness === 'source_graph_verified') &&
      [item.name, item.id, item.category, item.designer].join(' ').toLowerCase().includes(query));
    results.sort((a,b) => position(a)-position(b) || a.name.localeCompare(b.name));
    if (!results.length) continue;
    const section = document.createElement('section');
    section.className = 'circuit-cluster';
    section.dataset.group = group;
    const heading = document.createElement('h3');
    heading.textContent = group;
    const grid = document.createElement('div');
    grid.className = 'circuit-bubbles';
    section.append(heading,grid);
    for (const item of results) {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'circuit-bubble';
      button.dataset.id = item.id;
      const label = document.createElement('span');
      label.className = 'circuit-bubble-label';
      const title = document.createElement('span');
      title.textContent = item.name;
      const note = document.createElement('small');
      note.textContent = circuitSummary(item);
      label.append(title, note);
      button.append(circuitMark(group),label);
      if ($('#current').textContent === item.name) {
        button.setAttribute('aria-current','true');
        const marker = document.createElement('span');
        marker.className = 'circuit-current-mark';
        marker.setAttribute('aria-hidden','true');
        marker.textContent = '✓';
        button.append(marker);
      }
      button.disabled = !hostedStudio && item.mode === 'module';
      button.onclick = () => { $('#library').close(); openEntry(item); };
      grid.append(button);
    }
    entries.append(section);
  }
  if (!entries.children.length) {
    const empty = document.createElement('p');
    empty.className = 'circuit-empty';
    empty.textContent = 'No results. Try a different category or search.';
    entries.append(empty);
  }
  const buttons = entries.querySelectorAll('button');
  const announcement = !buttons.length ? 'No circuit results.' :
    buttons.length === 1 && !buttons[0].disabled && query ? 'One circuit result. Press Enter to open it.' :
    buttons.length === 1 ? 'One circuit result.' : buttons.length+' circuit results.';
  const status = $('#library-search-status');
  if (status.textContent !== announcement) status.textContent = announcement;
  for (const button of $('#categories').children)
    button.setAttribute('aria-pressed', String(button.textContent === category));
}
for (const name of categories) {
  const button = document.createElement('button');
  button.textContent = name;
  button.onclick = () => { category = name; renderLibrary(); };
  $('#categories').append(button);
}
$('#pre').onclick = () => {
  $('#search').value = '';
  category = 'All';
  renderLibrary();
  $('#library').showModal();
  $('#entries').scrollTop=0;
};
$('#search').oninput = renderLibrary;
$('#complete-source-only').onchange = renderLibrary;
$('#search').onkeydown = event => {
  if (event.isComposing) return;
  if (event.key === 'Escape') {
    // A native search field may clear itself instead of cancelling the dialog.
    event.preventDefault();
    $('#library').close();
    return;
  }
  if (event.key !== 'Enter' || event.repeat || !event.target.value.trim()) return;
  const results = $('#entries').querySelectorAll('button');
  if (results.length !== 1 || results[0].disabled) return;
  event.preventDefault();
  results[0].click();
};
$('#dismiss').onclick = () => $('#library').close();
$('#import-library').onclick = () => { $('#library').close(); $('#file').click(); };
$('#inspect-checks').onclick = () => $('#validation-tab').click();
let exportRequest = 0;
$('#export').onclick = () => {
  if (!referenceResult.hidden) return $('#reference-download-vult').click();
  if (downloadableVult || compiled) downloadVult(downloadableVult || compiled.source, 'circuit.vult');
  else {
    $('#t3').focus();
    const request = ++exportRequest;
    $('#export').disabled = true;
    const pending = $('#t3').onclick();
    // Changing the listening probe invalidates measurements, not the output source.
    const token = vultRevision;
    pending.then(() => {
      if (request !== exportRequest || !referenceResult.hidden) return;
      if (token === vultRevision && downloadableVult) downloadVult(downloadableVult, 'circuit.vult');
      $('#export').disabled = !circuitReady || !!dirty;
    });
  }
};
const wdfDialog = $('#wdf-dialog');
let wdfRequest = 0;
wdfDialog.onclose = () => { wdfRequest++; };
$('#wdf').onclick = async () => {
  const ticket = ++wdfRequest, token = revision;
  const status = $('#wdf-status'), files = $('#wdf-files');
  files.hidden = true;
  status.textContent = 'Checking the output path…';
  wdfDialog.showModal();
  if (!referenceResult.hidden || !C.every(c=>['R','L','C'].includes(c.k) && !isPot(c))) {
    status.textContent = 'Choose a fixed RLC circuit such as RC low-pass. Active devices and variable resistors need a different model.';
    return;
  }
  if (!circuitReady || dirty || $('#export').disabled) {
    status.textContent = 'Apply a valid netlist before exporting.';
    return;
  }
  const netlist = currentNetlist();
  const current = () => ticket===wdfRequest && wdfDialog.open && token===revision &&
    circuitReady && !dirty && referenceResult.hidden && !$('#export').disabled && currentNetlist()===netlist;
  const changed = () => {
    status.textContent = 'Circuit changed. Reopen WDF to refresh the files.';
    files.hidden = true;
  };
  try {
    const response = await fetch(mount+'/wdf', {method:'POST',body:netlist,headers:{'Content-Type':'text/plain'}});
    if (!response.ok) throw Error(response.status===422 ? await response.text() : 'WDF service unavailable.');
    const result = await response.json();
    if (ticket!==wdfRequest) return;
    if (!current()) return changed();
    status.textContent = 'IN → OUT · Current values · Generated source, unverified';
    for (const [format,file] of [['vult','Circuit.vult'],['cpp','Circuit.hpp']]) {
      $('#wdf-'+format).onclick = () => {
        if (!current()) return changed();
        downloadVult(result[format],file);
      };
    }
    files.hidden = false;
  } catch(error) {
    if (ticket===wdfRequest) status.textContent = error.message;
  }
};
async function openEntry(item) {
  return window.music ? music.changeCircuit(item,loadEntry) : loadEntry(item);
}
async function loadEntry(item) {
  cancelPendingUpload();
  clearImportState();
  const version = ++uploadVersion;
  $('#audit-panel').hidden = true;
  showPdfIntake();
  if (playing) $('#play').click();
  referenceAudio.pause();
  stopComparison();
  stopLive();
  if (item.mode==='logic' || item.mode==='instrument') return openCatalogModel(item);
  if (item.mode === 'drive') return openDrive(item);
  if (item.mode === 'player' || item.mode === 'module') {
    $('#msg').textContent = 'Preparing ' + item.name + '…';
    try {
      if (item.mode === 'player') {
        await openOscillator(item, version);
        if (version === uploadVersion) $('#msg').textContent = '';
        return;
      }
      const response = await fetch(mount + '/studio/circuits/' + encodeURIComponent(item.id));
      if (!response.ok) throw Error('Model unavailable. Check server dependencies.');
      const model = await response.json();
      if (version === uploadVersion) {
        showReferenceResult(model);
        $('#msg').textContent = '';
      }
    } catch (error) {
      if (version === uploadVersion) $('#msg').textContent = error.message;
    }
    return;
  }
  clearReferenceResult();
  selectTab('overview-tab');
  $('#measure-tab').click();
  load(item.netlist, null, null, item.name, configureContacts(item), false, item);
}

// Use fresh solver state for offline tests. Never disturb the listening probe or live history.
function isolated(netlist, operation) {
  const saved = [C, nodes, NI, N, M, Ainv, probe, x, fs, R_];
  try {
    fs = studioRate;
    parse(netlist);
    return operation();
  } finally {
    [C, nodes, NI, N, M, Ainv, probe, x, fs, R_] = saved;
  }
}
function simulate(netlist, input, node = 'OUT') {
  return isolated(netlist, () => {
    probe = NI[node.toLowerCase()];
    if (!probe || N > 32) throw Error('Offline analysis requires a valid probe and at most 32 nodes.');
    build();
    const output = Float64Array.from(input, step);
    if (!output.every(Number.isFinite)) throw Error('Unstable simulation.');
    return output;
  });
}
function signature(netlist) {
  return isolated(netlist, () => C.map(c =>
    [c.n, nodes[c.o], nodes[c.a], nodes[c.b], c.model || c.v?.toPrecision(14)].join(':')).sort().join('|'));
}
const references = new Map(library.flatMap(item => [item,...(item.positions || [])]).filter(item => item.ac || item.dc).map(item => [signature(item.netlist), item]));
const impulse = new Float64Array(8192);
impulse[0] = 1;
function spectrum(signal, hz) {
  const angle = 2 * Math.PI * hz / studioRate;
  let re = 0, im = 0;
  for (let i = 0; i < signal.length; i++) {
    re += signal[i] * Math.cos(angle * i);
    im -= signal[i] * Math.sin(angle * i);
  }
  return {hz, db:20 * Math.log10(Math.max(1e-15, Math.hypot(re, im))), phase:Math.atan2(im, re) * 180 / Math.PI};
}
function pitchHz() { return 40 * 100 ** Number($('#freq').value); }
function pairs(id, rows) {
  $('#'+id).replaceChildren(...rows.flatMap(([label, value, field]) => {
    const term = document.createElement('dt'), data = document.createElement('dd');
    if(field)data.id=field;
    term.textContent = label;
    data.textContent = value;
    return [term, data];
  }));
}
function dcOffsetRow(){
  return ['DC offset', measurement ? measurement.dc_v.toFixed(5)+' V' : '—', 'dc-offset'];
}
const linearLegend=$('#response-legend').innerHTML;
const linearNote=$('#response-note').textContent;
const linearLabel=$('#response').getAttribute('aria-label');
const sweep=Float64Array.from({length:201},(_,i)=>(i-100)/100);

function dynamicPort(){return diodeNetwork() && C.some(c=>c.k==='C');}
function showTransfer(net,node){
  const values=simulate(net,sweep,node);
  const field=dynamicPort()?'ramp_transfer':'dc_transfer';
  analysis={node,[field]:Array.from(values,(y,i)=>[sweep[i],y])};
  pairs('readings',[
    ['Probe',node],['−1 V input',values[0].toFixed(5)+' V'],
    ['Zero input',values[100].toFixed(5)+' V'],['+1 V input',values[200].toFixed(5)+' V'],
    ['Temperature','27 °C'],dcOffsetRow()
  ]);
  plotTransfer(analysis[field]);
}
function plotTransfer(points){
  const canvas=$('#response'),g=canvas.getContext('2d'),w=canvas.clientWidth;
  if(!w)return;
  const ratio=devicePixelRatio||1, left=38, right=w-18;
  canvas.width=w*ratio;canvas.height=168*ratio;
  g.scale(ratio,ratio);
  const x=v=>left+(v+1)*(right-left)/2, y=v=>76-62*v;
  g.font='11px monospace';
  g.fillStyle='#b1bfb4';
  for(const v of [-1,-.5,0,.5,1]){
    g.strokeStyle=v===0?'#758b7b':'#29392f';
    g.beginPath();g.moveTo(x(v),14);g.lineTo(x(v),138);
    g.moveTo(left,y(v));g.lineTo(right,y(v));g.stroke();
    g.textAlign='center';g.fillText(v,x(v),155);
    g.textAlign='right';g.fillText(v,left-6,y(v)+4);
  }
  g.beginPath();g.strokeStyle='#39e783';g.lineWidth=2;
  for(const [input,output] of points)g.lineTo(x(input),y(output));
  g.stroke();
}
const rampScope = 'One 201-sample ramp from rest at 48 kHz · browser vs compiled Vult only. SPICE, zero-order hold (ZOH) and hardware not tested.';
function validateTransfer(v,baseline,rendered){
  v.max_error_v=baseline.reduce((max,y,i)=>Math.max(max,Math.abs(y-rendered[i])),0);
  v.limits={browser_v:1e-6,spice_v:1e-5};
  v.dc_points=(matched?.dc||[]).map(([input,reference])=>{
    const output=rendered[Math.round((input+1)*100)];
    return {input,reference,output,error_v:output-reference};
  });
  v.scope=matched?'Browser, compiled Vult and ngspice DC':'Browser and compiled Vult only';
  const ok=v.max_error_v<=v.limits.browser_v && v.dc_points.every(p=>Math.abs(p.error_v)<=v.limits.spice_v);
  v.fidelity=ok?'Passed':'Failed';
  if(dynamicPort()){
    v.scope=rampScope;
    v.detail=rampScope+' Peak ramp error '+v.max_error_v.toExponential(2)+' V.';
    return;
  }
  v.detail='Browser vs Vult · peak DC sweep error '+v.max_error_v.toExponential(2)+' V. '+
    (matched?'Vult vs ngspice · 9 DC points, peak error '+
      Math.max(...v.dc_points.map(p=>Math.abs(p.error_v))).toExponential(2)+' V.':'SPICE not tested.');
}
function measureResponse() {
  if (!circuitReady || dirty || !referenceResult.hidden) return;
  const net = currentNetlist(), node = nm(probe);
  try {
    if(diodeNetwork())return showTransfer(net,node);
    const out = simulate(net, impulse, node);
    if (Math.abs(out.at(-1)) > 1e-7) throw Error('Impulse has not settled. Response unavailable.');
    const response = Array.from({length:121}, (_,i) => spectrum(out, 20 * 1000 ** (i/120)));
    let latency = 0;
    for (let i=1; i<out.length; i++) if (Math.abs(out[i]) > Math.abs(out[latency])) latency = i;
    const threshold = Math.max(...response.map(row => row.db)) - 3.0103;
    const edges = [];
    response.slice(1).forEach((b,i) => {
      const a = response[i];
      if ((a.db < threshold) !== (b.db < threshold))
        edges.push(a.hz * (b.hz/a.hz) ** ((threshold-a.db)/(b.db-a.db)));
    });
    const tone = Math.round(pitchHz()*8192/studioRate) * studioRate/8192;
    const sine = Float64Array.from({length:16384}, (_,i)=>Math.sin(2*Math.PI*tone*i/studioRate));
    const steady = simulate(net, sine, node).subarray(8192);
    const fundamental = spectrum(steady, tone).db;
    let distortion = 0;
    for (let h=2; h<=10 && h*tone<studioRate/2; h++)
      distortion += 10 ** ((spectrum(steady, h*tone).db-fundamental)/10);
    const thd = fundamental > -120 ? Math.sqrt(distortion)*100 : null;
    const atPitch = spectrum(out, pitchHz());
    analysis = {node, sample_rate_hz:studioRate, impulse_samples:out.length, response,
      peak_index:latency, minus_3db_hz:edges, thd_percent:thd, sine_hz:tone, at_pitch:atPitch};
    pairs('readings', [
      ['Gain at '+Math.round(atPitch.hz)+' Hz', atPitch.db.toFixed(2)+' dB'],
      ['Phase', atPitch.phase.toFixed(1)+'°'],
      ['−3 dB from peak', edges.length ? edges.map(Math.round).join(' / ')+' Hz' : 'Outside range'],
      ['Peak latency', latency+(latency===1?' sample':' samples')],
      ['THD · '+Math.round(tone)+' Hz', thd === null ? 'Unavailable' : thd < .0001 ? '<0.0001%' : thd.toFixed(4)+'%'],
      dcOffsetRow()
    ]);
    plot(response);
  } catch (error) { $('#readings').textContent = error.message; }
}
function plot(points) {
  const canvas = $('#response'), g = canvas.getContext('2d');
  const low = Math.floor(Math.min(-10,...points.map(p=>p.db))/10)*10;
  const high = Math.ceil(Math.max(0,...points.map(p=>p.db))/10)*10;
  const width = canvas.clientWidth;
  if (!width) return;
  const height = 168, left = 46, right = width - 33;
  const ratio = devicePixelRatio || 1;
  canvas.width = width * ratio;
  canvas.height = height * ratio;
  g.scale(ratio,ratio);
  g.font = '11px monospace';
  g.fillStyle = '#b1bfb4';
  g.strokeStyle = '#29392f';
  for (let i=0; i<=4; i++) {
    const y = 14+i*31;
    g.textAlign = 'right';
    g.fillText(+(high-(high-low)*i/4).toFixed(1),left-5,y+4);
    g.textAlign = 'left';
    g.fillText(180-90*i,right+4,y+4);
    g.beginPath(); g.moveTo(left,y); g.lineTo(right,y); g.stroke();
  }
  g.textAlign = 'center';
  for (const hz of (width<450 ? [20,100,1000,20000] : [20,100,500,2000,10000,20000])) {
    const x = left + (right-left)*Math.log10(hz/20)/3;
    g.fillText(hz>=1000 ? hz/1000+'k' : hz,x,157);
    g.beginPath(); g.moveTo(x,14); g.lineTo(x,138); g.stroke();
  }
  for (const phase of [false,true]) {
    g.strokeStyle = phase ? '#39e783' : '#c4adff';
    g.lineWidth = 1.8;
    g.beginPath();
    points.forEach((p,i) => {
      const jump = phase && i && Math.abs(p.phase-points[i-1].phase)>180;
      g[jump?'moveTo':'lineTo'](left+(right-left)*i/(points.length-1),14+124*(phase?(180-p.phase)/360:(high-p.db)/(high-low)));
    });
    g.stroke();
  }
}
new ResizeObserver(()=>{ if(analysis?.ramp_transfer)plotTransfer(analysis.ramp_transfer);else if(analysis?.dc_transfer)plotTransfer(analysis.dc_transfer);else if(analysis)plot(analysis.response); }).observe($('#response'));
function invalidateAnalysis({preserveSavedRuns=false}={}) {
  refreshSourceCompleteness(circuitReady);
  // Saved runs replay their own netlists, probe and stimulus.
  const keepPair = preserveSavedRuns && modePicker.value==='runs';
  revision++;
  analysis = validation = compiled = matched = null;
  clearTimeout(measurementTimer);
  if (!keepPair) resetComparison();
  const graph = $('#response');
  graph.getContext('2d').clearRect(0,0,graph.width,graph.height);
  $('#export').disabled = !circuitReady || !!dirty;
  $('#readings').replaceChildren();
  $('#verify').disabled = $('#report').disabled = !circuitReady || !!dirty;
  $('#verify-status').textContent = '';
  $('#comparison-table').hidden = true;
  $('#gates').replaceChildren();
  if (!circuitReady || dirty || !referenceResult.hidden) {
    $('#metadata').replaceChildren();
    $('#scope-note').textContent='Waiting for a valid circuit.';
    return;
  }
  matched = references.get(signature(currentNetlist()));
  const nonlinear=diodeNetwork();
  $('#response-legend').innerHTML=nonlinear?'<span>Probe · V</span><small>Input · V</small>':linearLegend;
  $('#response').setAttribute('aria-label',nonlinear?'DC transfer from minus one to plus one volt':linearLabel);
  $('#response-note').textContent=nonlinear?'Static Shockley model. The curve shows 201 DC voltages. Playback uses one volt peak.':linearNote;
  const title = $('#circuit-name').textContent;
  const original = library.find(item => item.name===title || (item.mode==='instrument' && title==='Monotron · R71 / C21'));
  pairs('metadata', [['Circuit', title], ['Category', original?.category || 'Custom'],
    ['Source', original?.designer || 'User netlist or file'], ['Listening probe', nm(probe)],
    ['Model', original?.mode==='instrument' ? 'R71 / C21 branch only' : nonlinear ? 'Shockley junctions · 27 °C' : 'Linear simulation'],
    ['SPICE reference', matched ? matched.name : 'No matching record']]);
  $('#scope-note').textContent = matched ? 'Validate OUT against five stored ngspice measurements and freshly compiled Vult at 48 kHz.' :
    'Validation checks the supported Vult output against the browser solver. No matching SPICE data is available.';
  if(nonlinear)$('#scope-note').textContent='DC sweep from −1 to +1 V. No junction capacitance, reverse breakdown or oversampling. '+
    (matched?'Validation includes nine ngspice DC points.':'No matching SPICE record.');
  if(dynamicPort()){
    $('#response').setAttribute('aria-label','Transient ramp from minus one to plus one volt');
    $('#response-note').textContent='201 consecutive samples at 48 kHz, starting from rest. Capacitor charge affects this curve.';
    $('#scope-note').textContent='Transient ramp from −1 to +1 V. '+rampScope;
  }
  if (C.some(isPot))
    $('#scope-note').textContent += ' VR sets the resistance from 1% to 100%. Export keeps this setting.';
  renderGates();
  if (!keepPair) configureComparison();
  measurementTimer = setTimeout(measureResponse,140);
}
function gateRows() {
  const v = validation;
  return [
    ['Recognition', 'Review', 'Check part names and values against the original.'],
    ['Connectivity', 'Review', 'Confirm terminals and nets in Components.'],
    ['Simulation', v?.simulation || 'Not tested', diodeNetwork()?'201 finite OUT voltages from −1 to +1 V.':'Finite 8,192-sample OUT impulse at 48 kHz.'],
    ['Compilation', v?.compilation || 'Not tested', 'Vult compiler and filter initialization.'],
    [dynamicPort() ? 'Ramp agreement' : 'Fidelity', v?.fidelity || 'Not tested', v?.detail || (dynamicPort() ? rampScope : 'Run validation for numerical limits.')],
    ['Hardware', comparisonEvidence?.mode==='hardware' ? 'Review' : 'Not tested', 'Requires calibrated paired recordings.']
  ];
}
function renderGates() {
  $('#gates').replaceChildren(...gateRows().map(([label,status,detail]) => {
    const item = document.createElement('details'), summary = document.createElement('summary');
    const badge = document.createElement('span');
    badge.textContent = status;
    badge.dataset.status = status;
    summary.textContent = label;
    summary.append(badge);
    item.append(summary,detail);
    return item;
  }));
}
async function sha256Text(text) {
  if (!crypto.subtle) return null;
  const digest = await crypto.subtle.digest('SHA-256',new TextEncoder().encode(text));
  return Array.from(new Uint8Array(digest),byte=>byte.toString(16).padStart(2,'0')).join('');
}
async function compileActive(token) {
  if (compiled) return compiled;
  const setting = resistanceFraction();
  const response = await fetch(mount+'/analyze', modelRequest());
  if (!response.ok) {
    const error = Error((await response.text()).slice(0,220));
    error.unsupported = response.status===422;
    throw error;
  }
  const result = await response.json();
  if (token!==revision) throw Error('Settings changed.');
  return compiled=compiledFilter(result,setting);
}
function compiledFilter(result,setting){
  if (!result.kernel) throw Error('No compiled filter available.');
  // Only run the compiler response from the same-origin converter, never uploaded code.
  const engine = {};
  new Function(result.kernel).call(engine);
  return {source:result.source, render(input) {
    const state = engine.Circuit_filter_sample_init?.();
    const out = Float64Array.from(input, value=>state===undefined ? engine.Circuit_filter_sample(value,setting) : engine.Circuit_filter_sample(state,value,setting));
    if (!out.every(Number.isFinite)) throw Error('Non-finite Vult output.');
    return out;
  }};
}
$('#verify').onclick = async () => {
  const token = revision;
  $('#verify').disabled = true;
  $('#verify-status').textContent = 'Testing OUT at 48 kHz…';
  const nonlinear=diodeNetwork(), input=nonlinear?sweep:impulse;
  const v = {tested_at:new Date().toISOString(), sample_rate_hz:studioRate, node:'OUT', ...(nonlinear?{sweep_samples:201}:{impulse_samples:8192}),
    simulation:'Not tested', compilation:'Not tested', fidelity:'Not tested'};
  try {
    const baseline = simulate(currentNetlist(), input);
    v.simulation = 'Passed';
    const model = await compileActive(token);
    if (token!==revision) return;
    v.compilation = 'Passed';
    const out = model.render(input);
    v.vult_sha256 = await sha256Text(model.source);
    v.netlist_sha256 = await sha256Text(currentNetlist());
    if (token!==revision) return;
    v.matched_reference = matched?.id || null;
    if(nonlinear){validateTransfer(v,baseline,out);return;}
    v.max_impulse_error = baseline.reduce((max,s,i)=>Math.max(max,Math.abs(s-out[i])),0);
    v.limits = {impulse:1e-6, gain_db:.001, phase_deg:.01};
    v.points = (matched?.ac || []).map(([hz,analog_hz,db,phase])=>{
      const measured = spectrum(out,hz);
      return {hz,analog_hz,db,phase,vult:measured,delta_db:measured.db-db,delta_deg:(measured.phase-phase+540)%360-180};
    });
    v.scope = matched ? 'Browser, compiled Vult and ngspice AC' : 'Browser and compiled Vult only';
    const ok = v.max_impulse_error<=v.limits.impulse && v.points.every(row=>
      Math.abs(row.delta_db)<=v.limits.gain_db && Math.abs(row.delta_deg)<=v.limits.phase_deg);
    v.fidelity = ok ? 'Passed' : 'Failed';
    v.detail = 'Browser vs Vult · peak impulse error '+v.max_impulse_error.toExponential(2)+' (limit 1e−6). '+
      (matched ? 'Vult vs ngspice · bilinear-mapped AC limits ±0.001 dB and ±0.01°.' : 'SPICE not tested.');
    $('#comparison-table').hidden = !matched;
    $('#comparison-table tbody').replaceChildren(...v.points.map(row=>
      tableRow([row.hz,row.delta_db.toExponential(2),row.delta_deg.toExponential(2)])));
  } catch (error) {
    if (token!==revision) return;
    if (v.simulation!=='Passed') v.simulation='Failed';
    else if (v.compilation!=='Passed') v.compilation=error.unsupported?'Unsupported':'Failed';
    else v.fidelity='Failed';
    v.detail = error.message;
  } finally {
    if (token===revision) {
      validation = v;
      $('#verify-status').textContent = v.detail;
      $('#verify').disabled = false;
      renderGates();
    }
  }
};

// Audition a measured cycle at the recorded Vult frequency, with DC removed.
function oscillatorAudio(report, channel) {
  const cycle = report.vult.samples.map(pair => pair[channel]);
  const mean = cycle.reduce((a,b) => a+b, 0) / cycle.length;
  const samples = Float32Array.from({length:4*studioRate}, (_,i) => {
    const phase = i * report.vult.hertz / studioRate % 1;
    const fade = Math.min(1, i/240, (4*studioRate-1-i)/240);
    return (cycle[Math.floor(phase*cycle.length)] - mean) * 0.08 * fade;
  });
  return monoWav(samples);
}

function drawTrace(canvas, report, channel) {
  const g = canvas.getContext('2d');
  const {width, height} = canvas;
  g.clearRect(0,0,width,height);
  g.font = '20px system-ui';
  g.fillStyle = '#b8cdbd';
  for (const v of [0, 2.5, 5]) g.fillText(v+' V', 2, height-13-v*34);
  for (const [series,color,dash] of [[report.falstad,'#82d7ff',[]],[report.vult,'#ffb86c',[8,6]]]) {
    g.beginPath();
    g.setLineDash(dash);
    g.lineWidth = 3;
    g.strokeStyle = color;
    series.samples.forEach((pair,i) => g.lineTo(64+(width-70)*i/series.samples.length,height-20-pair[channel]*34));
    g.stroke();
  }
}

async function openOscillator(item, version) {
  const base = hostedStudio ? mount+'/references/' : 'references/';
  const [data, code] = await Promise.all(['falstad-oscillator.json','falstad_oscillator.vult'].map(async file => {
    const response = await fetch(base+file);
    if (!response.ok) throw Error('Oscillator reference unavailable.');
    return response.text();
  }));
  if (version !== uploadVersion) return;
  const report = JSON.parse(data);
  clearReferenceResult();
  showReferenceCard(null);
  $('#reference-netlist').textContent = '';
  $('#reference-source').textContent = code;
  $('#reference-download-vult').onclick = () => downloadVult(code,'falstad_oscillator.vult');
  $('#osc-original').href = report.falstad.source;
  $('#osc-data').href = base+'falstad-oscillator.json';
  const summary = 'CircuitJS '+report.falstad.hertz.toFixed(2)+' Hz · Vult '+report.vult.hertz.toFixed(2)
    +' Hz · '+report.frequencyErrorPercent.toFixed(2)+'% frequency difference';
  $('#trace-summary').textContent = summary;
  $('#reference-status').textContent = '5 V Schmitt trigger · 100.5 kΩ timing path · 39 nF capacitor';
  $('#reference-stimulus').textContent = 'Nominal Vult cycle · 4 seconds at 48 kHz, with DC removed.';
  for (const [channel,id] of ['square','buffered'].entries()) {
    drawTrace($('#'+id), report, channel);
    $('#'+id+'-error').textContent = (channel?'Buffered':'Schmitt')+' phase-aligned RMS error: '+report.rmse[channel].toFixed(3)+' V';
  }
  activateReference(item.name,item.designer,item,summary);
  const output = $('#osc-output');
  const selectProbe = output.onchange;
  output.selectedIndex = 0;
  output.onchange = () => {
    selectProbe();
    referenceAudio.pause();
    if (referenceAudioUrl) URL.revokeObjectURL(referenceAudioUrl);
    const audio = oscillatorAudio(report,output.selectedIndex);
    referenceAudioUrl = URL.createObjectURL(audio);
    referenceAudio.src = referenceAudioUrl;
    $('#reference-download-audio').onclick = () => downloadBlob(audio,output.selectedIndex?'buffered.wav':'schmitt.wav');
  };
  output.onchange();
}
