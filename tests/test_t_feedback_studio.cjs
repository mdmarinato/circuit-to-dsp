// Node control-flow checks for Studio scripts, not a DOM or browser qualification.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const html = fs.readFileSync(path.join(__dirname, '../web/circuit-studio.html'), 'utf8');
function production(start, end) {
  const from = html.indexOf(start);
  const to = html.indexOf(end, from + start.length);
  assert.ok(from >= 0 && to > from, 'Studio control-flow seam moved: ' + start);
  return html.slice(from, to);
}
const code = [
  production("const kicadXmlType=", 'let inkStart, checkingInk=false;'),
  production('const importTitles=', "$('#pick-another-file').onclick"),
  production('function cancelPendingUpload(){', 'function clearPortBinding(){'),
  production('function showNativeTopology(', 'function selectedPorts(){'),
  production('async function openFile(file){', "$('#instrument-mode').onclick"),
].join('\n');

function harness(mount, reply, httpStatus = 200, native = false) {
  const previous = {netlist: 'previous RC netlist', graph: {id:'previous RC graph'}};
  const state = {...previous};
  const nodes = new Map();
  let loads = 0, exportRequests = 0, directExports = 0, graphDownload, coverageClears = 0;
  function $(id) {
    if (!nodes.has(id)) nodes.set(id, {
      hidden: true, dataset: {}, textContent: '', contains: () => false,
      removeAttribute: key => { if (key === 'data-state') delete $(id).dataset.state; },
      setAttribute() {}, focus() {}, click() { assert.equal(id, '#t3'); ++exportRequests; },
    });
    return nodes.get(id);
  }
  const file = {name: native === 'asc' ? 'drawing.ASC' : native ? 'hierarchy.xml' : 'owned-feedback.cir', size: 128, type: 'application/octet-stream',
    arrayBuffer: async () => new ArrayBuffer(128)};
  const context = vm.createContext({
    $, mount, hostedStudio: true, uploadVersion: 0, window: {}, AbortController, Blob, TypeError,
    document: {body: {}}, digest: async () => '0'.repeat(64), playing: false, referenceAudio: {pause() {}},
    activeFile: undefined, interruptedFile: undefined, pendingUpload: undefined, pendingUploadFile: undefined,
    schematicInspection: {reset() {}},
    clearPortBinding() {}, clearAttenuatorChoice() {}, clearGeneratedSynth() {},
    clearSourceCompleteness() { ++coverageClears; },
    showPdfIntake() {}, clearReferenceResult() {}, stopLive() {}, stopComparison() {},
    C: [1], nm: () => 'OUT', probe: 0, selectTab() {}, showOriginalSource() {},
    load(netlist, graph) { ++loads; Object.assign(state, {netlist, graph}); return true; },
    setVultDownload() { ++directExports; },
    downloadBlob(blob, name) { graphDownload = {blob, name}; },
    async fetch(url, options) {
      assert.equal(url, mount + '/circuit-graph');
      assert.equal(options.method, 'POST');
      assert.equal(options.body, file);
      assert.equal(options.headers['Content-Type'], native === 'asc' ? 'application/vnd.ltspice.asc' : native ? 'application/vnd.kicad.netlist+xml' : 'text/plain');
      if (httpStatus === 200) return {ok: true, json: async () => reply};
      return {
        ok: false, status: httpStatus,
        headers: new Headers({'Content-Type': 'text/plain'}),
        text: async () => reply,
      };
    },
  });
  vm.runInContext(code, context, {filename: 'circuit-studio.html: import control flow'});
  return {$, file, previous, state, open: () => context.openFile(file),
    calls: () => ({loads, exportRequests, directExports}), download: () => graphDownload, coverageClears: () => coverageClears};
}

for (const mount of ['', '/circuit2vult']) {
  test((mount || '/') + ' preserves active circuit on inspection-only feedback response', async () => {
    // Deliberately retain graph AND netlist, as reply_graph does for a blocked
    // feedback solver, to prevent regressions that check only for their absence.
    const reply = {
      graph: {components: [{id: 'O1', kind: 'o', origin: {kind: 'netlist'}}]},
      netlist: 'blocked feedback netlist', pages: [],
      message: 'Unsupported feedback. The previous circuit remains active. Download the recognized graph for inspection.',
    };
    const h = harness(mount, reply);
    await h.open();
    assert.ok(h.coverageClears()>0, "Unverified import must clear old completeness evidence.");
    assert.deepEqual(h.state, h.previous);
    assert.deepEqual(h.calls(), {loads: 0, exportRequests: 0, directExports: 0});
    assert.equal(h.$('#import-status').dataset.state, 'unsupported');
    assert.equal(h.$('#msg').textContent, reply.message);
    assert.equal(h.$('#audition-import').hidden, true);
    assert.equal(h.$('#check-import').hidden, true);
    assert.equal(h.$('#save-graph').hidden, false);
    h.$('#save-graph').onclick();
    assert.equal(h.download().name, 'recognized-graph.json');
    assert.deepEqual(JSON.parse(await h.download().blob.text()), reply.graph);
  });

  test((mount || '/') + ' recognized control enters graph load and export path', async () => {
    const reply = {graph: {components: [{id: 'R1', kind:'r'}]}, netlist: 'recognized RC', pages: []};
    const h = harness(mount, reply);
    await h.open();
    assert.ok(h.coverageClears()>0, "New graph must not retain catalog completeness.");
    assert.deepEqual(h.state, {netlist: reply.netlist, graph: reply.graph});
    assert.deepEqual(h.calls(), {loads: 1, exportRequests: 1, directExports: 0});
    assert.equal(h.$('#import-status').dataset.state, 'recognized');
    assert.equal(h.$('#save-graph').hidden, true);
  });

  test((mount || '/') + ' native hierarchy reports counts and refuses mixed or stale replies', async () => {
    const report = {native_topology: {scope:'hierarchical_topology_only', source_sha256:'0'.repeat(64),
      sheets:4, components:127, nets:93, pin_contacts:375, cross_instance_net_count:9,
      declared_pin_contacts:375, absent_declared_pin_contacts:0, original_inventory_verified:false},
      message:'The previous circuit remains active.'};
    const partial = {...report,native_topology:{...report.native_topology,
      pin_contacts:313,declared_pin_contacts:335,absent_declared_pin_contacts:22}};
    for (const [reply, expected] of [[report,'inspected'], [partial,'inspected'],
      [{...report,native_topology:{...report.native_topology,original_inventory_verified:true}},'failed'],
      [{...partial,native_topology:{...partial.native_topology,absent_declared_pin_contacts:0}},'failed'],
      [{...report,netlist:'do not load'},'failed'],
      [{...report,native_topology:{...report.native_topology,source_sha256:'1'.repeat(64)}},'failed']]) {
      const h = harness(mount, reply, 200, true);
      await h.open();
      assert.deepEqual(h.state, h.previous);
      assert.deepEqual(h.calls(), {loads:0, exportRequests:0, directExports:0});
      assert.equal(h.$('#import-status').dataset.state, expected);
      assert.equal(h.$('#save-graph').hidden, true);
      if (expected==='inspected') {
        assert.match(h.$('#import-native-topology').textContent, /Original source inventory not verified/);
        assert.match(h.$('#import-native-topology').textContent,
          reply===partial ? /22 absent from net rows/ : /375 pin contacts/);
      }
    }
  });

  test((mount || '/') + ' passive test source is audited and never executed', async () => {
    const graph = {native_spice:{format:'passive_spice_ac_test',source_sha256:'0'.repeat(64)}};
    const h = harness(mount, {graph,netlist:'recognized RC',pages:[]});
    await h.open();
    assert.equal(h.$('#import-status').dataset.state, 'recognized');
    assert.match(h.$('#msg').textContent, /test source and sweep were not run/);
    assert.deepEqual(h.calls(), {loads:1, exportRequests:1, directExports:0});
    const stale = harness(mount, {graph:{native_spice:{...graph.native_spice,source_sha256:'1'.repeat(64)}},
      netlist:'do not load',pages:[]});
    await stale.open();
    assert.equal(stale.$('#import-status').dataset.state, 'failed');
    assert.deepEqual(stale.state, stale.previous);
    assert.deepEqual(stale.calls(), {loads:0, exportRequests:0, directExports:0});
  });

  test((mount || '/') + ' ASC accepts only source-bound metadata without replacing the circuit', async () => {
    const inspection = {scope:'ltspice_asc_metadata_only', source_sha256:'0'.repeat(64),
      symbol_instances:1, explicit_x_instances:1, embedded_subcircuits:0,
      file_reference_directives:1, connectivity_verified:false, model_libraries_loaded:false,
      symbol_definitions_loaded:false, simulation_executed:false, export_ready:false};
    const reply = {kind:'ltspice_asc_inspection', message:'Read only.', inspection};
    const h = harness(mount, reply, 200, 'asc');
    await h.open();
    assert.equal(h.$('#import-status').dataset.state, 'inspected');
    h.$('#save-graph').onclick();
    assert.equal(h.download().name, 'ltspice-inspection.json');
    assert.deepEqual(JSON.parse(await h.download().blob.text()), inspection);
    for(const candidate of [
      {...reply, netlist:'do not import this'},
      {...reply, inspection:{...inspection,source_sha256:'1'.repeat(64)}},
      {...reply, inspection:{...inspection,model_libraries_loaded:true}},
    ]){
      const refused = harness(mount, candidate, 200, 'asc');
      await refused.open();
      assert.equal(refused.$('#import-status').dataset.state, 'failed');
      assert.equal(refused.$('#save-graph').hidden, true);
      assert.deepEqual(refused.state, refused.previous);
      assert.deepEqual(refused.calls(), {loads:0, exportRequests:0, directExports:0});
    }
    assert.deepEqual(h.state, h.previous);
    assert.deepEqual(h.calls(), {loads:0, exportRequests:0, directExports:0});
  });

  test((mount || '/') + ' unsupported model HTTP error preserves active circuit', async () => {
    const reason = 'Unsupported amplifier model.';
    const h = harness(mount, reason, 422);
    await h.open();
    assert.deepEqual(h.state, h.previous);
    assert.deepEqual(h.calls(), {loads: 0, exportRequests: 0, directExports: 0});
    assert.equal(h.$('#import-status').dataset.state, 'failed');
    assert.equal(h.$('#msg').textContent, reason);
    assert.equal(h.$('#save-graph').hidden, true);
  });
}


test('component sources preserve imported AC-deck labels and the non-executed test envelope', () => {
  const nodes = new Map();
  const element = () => ({
    textContent: '', hidden: true, dataset: {}, children: [],
    replaceChildren(...children) { this.children = children; },
    removeAttribute() {},
  });
  const $ = id => {
    if (!nodes.has(id)) nodes.set(id, element());
    return nodes.get(id);
  };
  const context = vm.createContext({$, document:{createElement:element}});
  vm.runInContext(production('function showGraphSources(', 'let routing ='), context);
  const origin = {kind:'passive_spice_ac_test',line:4,reference:'r2',
    pin_nets:{1:'IN',2:'Filter-Node'},value_label:'1.0E+4'};
  const graph = {components:[{id:'r2',kind:'r',origin,pins:[{node:'in'},{node:'n1'}]}],
    native_spice:{format:'passive_spice_ac_test',test_source:{line:2,reference:'VIN'},
      ac_sweep:{line:5,points_per_decade:20,start_hz:10,stop_hz:100000}}};
  context.showGraphSources(graph, null);
  assert.equal($('#graph-envelope').hidden, false);
  assert.equal($('#graph-envelope').textContent,
    'Test source VIN (line 2) and AC sweep (line 5) were not run. Only the passive circuit was imported.');
  assert.equal($('#graph-sources').children[0].textContent,
    'r2 · SPICE AC deck · line 4 · pin 1 → IN · pin 2 → Filter-Node · SPICE value 1.0E+4');

  context.showGraphSources({components:[{...graph.components[0],
    origin:{...origin,kind:'kicad_spice'}}]}, null);
  assert.equal($('#graph-envelope').hidden, true);
  assert.equal($('#graph-envelope').textContent, '');
  assert.match($('#graph-sources').children[0].textContent, /KiCad-style SPICE/);
  context.showGraphSources(null, null);
  assert.equal($('#graph-evidence').hidden, true);
});
