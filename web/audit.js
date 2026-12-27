// Record full-rate solver output before the monitor gain and soft clipping.
const sampleCount = 4096;
const runs = [];
let circuitReady = false;
let samples = 0;
let power = 0;
let peak = 0, sum = 0;
let measurement;

function resetMeasurement() {
  samples = power = peak = sum = 0;
  measurement = null;
  $('#capture').disabled = true;
  $('#probe-rms').textContent = $('#probe-peak').textContent = '—';
  $('#sample-rate').textContent = fs / 1000 + ' kHz';
}

function measureSample(value) {
  if (!circuitReady || dirty) return;
  sum += value;
  power += value * value;
  peak = Math.max(peak, Math.abs(value));
  if (++samples < sampleCount) return;
  measurement = {dc_v:sum / samples, rms_v: Math.sqrt(power / samples), peak_v: peak, samples, sample_rate_hz: fs};
  $('#probe-rms').textContent = measurement.rms_v.toFixed(3) + ' V';
  $('#probe-peak').textContent = peak.toFixed(3) + ' V';
  const dc=$('#dc-offset');
  if(dc)dc.textContent=measurement.dc_v.toFixed(5)+' V';
  $('#capture').disabled = false;
  samples = power = peak = sum = 0;
}

function partsSnapshot() {
  return C.map(part => ({
    id: part.n,
    kind: part.k,
    nodes: (part.k === 'O' ? [part.o, part.a, part.b] : [part.a, part.b]).map(nm),
    unit: {R:'Ω', C:'F', L:'H'}[part.k],
    original: part.model || part.v0,
    current: part.model || part.v,
    origin: sourceParts.find(item => item.id.toUpperCase() === part.n)?.origin
  }));
}

function tableRow(values) {
  const row = document.createElement('tr');
  for (const value of values) row.insertCell().textContent = value;
  return row;
}

function updateParts() {
  const parts = partsSnapshot();
  const edits = parts.filter(part => part.original !== part.current).length;
  $('#edit-count').textContent = edits ? edits + ' modified' : 'Original values';
  $('#circuit-size').textContent = parts.length + ' parts · ' + nodes.length + ' nodes';
  $('#parts').replaceChildren(...parts.map(part => {
    const label = value => part.kind==='D' ? value.toUpperCase() : part.unit ? fmt(value) + part.unit : 'Ideal op-amp';
    const pins = part.kind === 'O'
      ? 'Out ' + part.nodes[0] + ' / − ' + part.nodes[1] + ' / + ' + part.nodes[2]
      : part.kind==='D' ? 'Anode '+part.nodes[0]+' / Cathode '+part.nodes[1] : part.nodes.join(' ↔ ');
    const row = tableRow([part.id, pins, label(part.original), label(part.current)]);
    row.dataset.c = part.id;
    row.style.setProperty('--part', 'var(--part-'+part.kind+')');
    row.cells[0].title = partKey[part.kind][0];
    if (part.original !== part.current) row.className = 'changed';
    return row;
  }));
}

function changedStimulus(){resetMeasurement();invalidateAnalysis({preserveSavedRuns:true});}
$('#wave').addEventListener('change', changedStimulus);
$('#freq').addEventListener('input', changedStimulus);
$('#close-audit').onclick = () => {
  $('#audit-panel').hidden = true;
  $('#pre').focus();
};
function snapshot() {
  if (!measurement || dirty || !circuitReady || !referenceResult.hidden) return;
  if (!analysis) measureResponse();

  const wave = $('#wave').value;
  return {
    id:runs.length+1,
    captured_at: new Date().toISOString(),
    circuit: $('#circuit-name').textContent,
    method: 'Browser simulation, pre-gain and pre-clip',
    stimulus: {wave, ...stimulusMetadata(wave), frequency_hz: wave === 'noise' ? null : 40 * 100 ** Number($('#freq').value)},
    probe: nm(probe),
    ...measurement,
    components: partsSnapshot(),
    contacts: routing ? {capacitor:routing.capacitor, load_connected:routing.loaded} : null,
    netlist: currentNetlist(),
    vult_source: compiled?.source || downloadableVult || null,
    analysis, validation, gates:gateRows(), comparison:comparisonEvidence ? structuredClone(comparisonEvidence) : null,
    independent_comparison: validation?.dc_points?.length ? 'ngspice_dc' : validation?.points?.length ? 'ngspice_ac' : 'not_run'
  };
}
function exportJSON(data, name) {
  downloadBlob(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}),name);
}
// Only display a ramp scope when the recorded validation explicitly identifies it.
function recordedRampScope(run) {
  return run.validation?.scope === rampScope ? run.validation.scope : '';
}
$('#capture').onclick = () => {
  const run = snapshot();
  if (!run) return;
  runs.push(run);
  const pitch = run.stimulus.frequency_hz;
  run.changes = run.components.filter(p=>p.original!==p.current).map(p=>p.id+' '+fmt(p.current)+p.unit).join(', ') || 'Original';
  if(run.contacts)run.changes += ' · '+run.contacts.capacitor+' · load '+(run.contacts.load_connected?'on':'off');
  const row = tableRow([
    run.id, run.captured_at.slice(11, 23), run.circuit, run.changes,
    pitch ? run.stimulus.wave+' · '+Math.round(pitch)+' Hz' : run.stimulus.wave,
    run.probe, run.rms_v.toFixed(4)+' V', run.peak_v.toFixed(4)+' V',
    fs/1000+' kHz', run.validation?.fidelity || 'Not tested'
  ]);
  const scope = recordedRampScope(run);
  if (scope) {
    const note = document.createElement('small');
    note.textContent = ' · Ramp agreement: '+scope;
    row.cells[9].append(note);
  }
  const check = document.createElement('input');
  check.type = 'checkbox';
  check.value = run.id;
  check.setAttribute('aria-label', 'Select run '+run.id);
  check.onchange = () => {
    $('#compare-runs').disabled = document.querySelectorAll('#runs input:checked').length!==2;
    $('#history-comparison-status').textContent = '';
  };
  row.cells[0].prepend(check);
  $('#runs').prepend(row);
  $('#count').textContent = runs.length;
  $('#save-log').disabled = $('#csv').disabled = false;
  $('#capture-status').textContent = 'Recorded run '+runs.length+' · See Test history to compare or export.';
};
$('#save-log').onclick = () => exportJSON({schema_version:2,runs}, 'circuit2dsp-runs.json');
$('#report').onclick = () => {
  const current=snapshot();
  if (!current) { $('#capture-status').textContent='Wait for a complete measurement window.'; return; }
  delete current.id;
  exportJSON({schema_version:2,current,runs}, 'circuit2dsp-report.json');
};
$('#csv').onclick = () => {
  const fields = ['id','captured_at','circuit','changes','probe','wave','frequency_hz','rms_v','peak_v','dc_v','sample_rate_hz','fidelity','independent_comparison','validation_scope'];
  const quote = value => {
    let text = String(value ?? '');
    if (typeof value==='string' && /^[\s]*[=+@-]/.test(text)) text="'"+text;
    return '"'+text.replaceAll('"','""')+'"';
  };
  const rows = runs.map(run=>{
    const values={...run,...run.stimulus,fidelity:run.validation?.fidelity ?? 'Not tested', validation_scope:recordedRampScope(run)};
    return fields.map(key=>quote(values[key])).join(',');
  });
  downloadBlob(new Blob([[fields.join(','), ...rows].join('\r\n')],{type:'text/csv'}),'circuit2dsp-runs.csv');
};
