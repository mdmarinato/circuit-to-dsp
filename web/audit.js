// Record full-rate solver output before the monitor gain and soft clipping.
const sampleCount = 4096;
const runs = [];
let circuitReady = false;
let samples = 0;
let power = 0;
let peak = 0;
let measurement;

function resetMeasurement() {
  samples = power = peak = 0;
  measurement = null;
  $('#capture').disabled = true;
  $('#probe-rms').textContent = $('#probe-peak').textContent = '—';
  $('#sample-rate').textContent = fs / 1000 + ' kHz';
}

function measureSample(value) {
  if (!circuitReady || dirty) return;
  power += value * value;
  peak = Math.max(peak, Math.abs(value));
  if (++samples < sampleCount) return;
  measurement = {rms_v: Math.sqrt(power / samples), peak_v: peak, samples, sample_rate_hz: fs};
  $('#probe-rms').textContent = measurement.rms_v.toFixed(3) + ' V';
  $('#probe-peak').textContent = peak.toFixed(3) + ' V';
  $('#capture').disabled = false;
  samples = power = peak = 0;
}

function partsSnapshot() {
  return C.map(part => ({
    id: part.n,
    kind: part.k,
    nodes: (part.k === 'O' ? [part.o, part.a, part.b] : [part.a, part.b]).map(nm),
    unit: {R:'Ω', C:'F', L:'H'}[part.k],
    original: part.v0,
    current: part.v,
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
    const label = value => part.unit ? fmt(value) + part.unit : 'Ideal op-amp';
    const pins = part.kind === 'O'
      ? 'Out ' + part.nodes[0] + ' / − ' + part.nodes[1] + ' / + ' + part.nodes[2]
      : part.nodes.join(' ↔ ');
    const row = tableRow([part.id, pins, label(part.original), label(part.current)]);
    row.dataset.c = part.id;
    if (part.original !== part.current) row.className = 'changed';
    return row;
  }));
}

$('#wave').addEventListener('change', resetMeasurement);
$('#freq').addEventListener('input', resetMeasurement);
$('#close-audit').onclick = () => {
  $('#audit-panel').hidden = true;
  $('#pre').focus();
};
$('#capture').onclick = () => {
  if (!measurement || dirty || !circuitReady || !referenceResult.hidden) return;
  const wave = $('#wave').value;
  const run = {
    captured_at: new Date().toISOString(),
    circuit: $('#circuit-name').textContent,
    method: 'Browser simulation, pre-gain and pre-clip',
    stimulus: {wave, frequency_hz: wave === 'noise' ? null : 40 * 100 ** Number($('#freq').value)},
    probe: nm(probe),
    ...measurement,
    components: partsSnapshot(),
    netlist: currentNetlist(),
    vult_source: downloadableVult || null,
    independent_comparison: 'not_run'
  };
  runs.push(run);
  const pitch = run.stimulus.frequency_hz;
  $('#runs').prepend(tableRow([
    run.captured_at.slice(11, 23), run.circuit, pitch ? wave + ' · ' + Math.round(pitch) + ' Hz' : wave,
    run.probe, run.rms_v.toFixed(4) + ' V', run.peak_v.toFixed(4) + ' V',
    fs / 1000 + ' kHz', run.vult_source ? 'Generated' : 'Unavailable'
  ]));
  $('#save-log').disabled = false;
  $('#capture-status').textContent = 'Recorded run ' + runs.length +
    ' · Browser simulation only. Export before reloading.';
};
$('#save-log').onclick = () => {
  const data = new Blob([JSON.stringify({schema_version: 1, runs}, null, 2)], {type:'application/json'});
  downloadBlob(data, 'circuit2dsp-runs.json');
};
