const assert=require('node:assert/strict');
const {test}=require('node:test');
const {profiles,commands}=require('../web/scoped-adder.js');
function entries(){
  return [12,15].flatMap(rail=>[[470,5600,100000],[4700,220000,82000],[47000,47000,6800]].map(b=>({
    id:'adder-'+rail+'-'+b.join('-'),rail_v:rail,source_load_ohm:b,inputs:6,outputs:2,
    all_jacks_plugged:true,base_rate_hz:48000,internal_rate_hz:384000,latency_samples:64,
    status:'scoped_reference',source_completeness:'partial',whole_circuit_DSP_qualified:false,
    plugin_qualified:false,physical_fidelity:'not_run',
    sustained_evidence:{scope:'actual_scoped_csv_runner_independent_synthetic_multitone_translated_signal_only',active_passed:12,active_total:12,idle_passed:12,idle_total:12,max_gain_error_db:.0004,max_phase_error_deg:.02,max_idle_v_per_unit:5e-9,receipt_sha256:'a'.repeat(64),hardware:'not_run'}
  })));
}
test('exact six scoped profiles, fixed download and local commands',()=>{
  const items=profiles(entries());assert.equal(items.length,6);
  const c=commands(items[0]);assert.equal(c.download,'studio/scoped-profiles/adder-12-470-5600-100000/source.zip');
  assert.match(c.run,/--rail 12 --boundary 470 5600 100000 --rate 48000/);
});
test('unexpected identity, scope and duplicate refused rather than fallback',()=>{
  for(const change of [{id:'../../app.py'},{rail_v:18},{inputs:1},{whole_circuit_DSP_qualified:true},{source_completeness:'source_graph_verified'}]){
    const x=entries();Object.assign(x[0],change);assert.throws(()=>profiles(x));
  }
  const duplicate=entries();duplicate[1]=duplicate[0];assert.throws(()=>profiles(duplicate));
  assert.throws(()=>commands({id:'../../secret',rail:12,b:[470,5600,100000]}));
});
test('offline archive path fixed and identical scope',()=>{
  const v=profiles(entries())[0];
  assert.equal(commands(v,true).download,'scoped-references/adder-12-470-5600-100000-source.zip');
  require('../web/scoped-reference-data.js');
  assert.equal(profiles(globalThis.scopedReferenceDownloads).length,6);
});
test('local six-input test CSV bounded and deterministic',()=>{
  const {testCsv}=require('../web/scoped-adder.js');
  const text=testCsv();assert.equal(text,testCsv());
  const rows=text.trimEnd().split('\n');
  assert.equal(rows.shift(),'in1,in2,in3,in4,in5,in6');
  assert.equal(rows.length,9600);
  let peaks=Array(6).fill(0);
  for(const row of rows){
    const values=row.split(',').map(Number);assert.equal(values.length,6);
    values.forEach((v,i)=>{assert.ok(Number.isFinite(v)&&Math.abs(v)<=.025);peaks[i]=Math.max(peaks[i],Math.abs(v));});
  }
  assert.ok(peaks.every(v=>v>.024));
});

test('missing or failing sustained evidence refuses a profile',()=>{
  const x=entries();x[0].sustained_evidence.max_gain_error_db=.002;assert.throws(()=>profiles(x));
  const y=entries();delete y[3].sustained_evidence;assert.throws(()=>profiles(y));
});

test('actual local fixture uses the fixed six-profile runtime, preserves both outputs and latency',()=>{
  require('../web/scoped-adder-kernels.js');
  const runtime=require('../web/scoped-adder-runtime.js');
  const {renderFixture}=require('../web/scoped-adder.js');
  for(const item of profiles(entries())){
    const r=renderFixture(item.id,runtime);
    assert.equal(r.identifier,item.id);assert.equal(r.frames,9600);assert.equal(r.latency,64);
    assert.ok(r.peak.every(v=>v>.01&&v<.1));assert.ok(r.rms.every(v=>v>.005&&v<.08));
    const rows=r.csv.trimEnd().split('\n');
    assert.equal(rows.shift(),'out1,out2');assert.equal(rows.length,9600);
    assert.ok(rows.every(row=>row.split(',').length===2&&row.split(',').every(v=>Number.isFinite(Number(v)))));
    assert.equal(r.csv,renderFixture(item.id,runtime).csv);
  }
  assert.throws(()=>renderFixture('not-a-profile',runtime));
  assert.throws(()=>renderFixture(profiles(entries())[0].id,{render:()=>[[NaN,0]]}));
});

test('explicit rate, exact plain ASCII input grammar and bounded six-input voltage frames',()=>{
  const {parseInput,testCsv,renderFixture,renderFrames}=require('../web/scoped-adder.js');
  const header='in1,in2,in3,in4,in5,in6\n';
  assert.deepEqual(parseInput(header+'-.1,+.1,0,1e-3,-0,0.\n',48000),[[-.1,.1,0,.001,-0,0]]);
  assert.equal(parseInput(header+'0,0,0,0,0,0\r\n',48000).length,1);
  for(const text of [header,header+'0,0,0,0,0\n',header+'0,0,0,0,0,0,0\n',header+'0,0,0,0,0,0\n\n',header+'0,0,0,0,0,NaN\n',
      header+'0,0,0,0,0,Infinity\n',header+'0,0,0,0,0,.1000001\n',header+'0,0,0,0,0,0x1\n',header+'0,0,0,0,0, 0\n',
      header+'0,0,0,0,0,"0"\n',header+'0,0,0,0,0,é\n',header+'0,0,0,0,0,1e999\n',header+'0,0,0,0,0,0\n'.repeat(65537)])
    assert.throws(()=>parseInput(text,48000));
  assert.throws(()=>parseInput(header+'0,0,0,0,0,0\n',44100));
  assert.throws(()=>parseInput(header+'0,0,0,0,0,0\n','48000'));
  assert.throws(()=>parseInput('a'.repeat(8*1024*1024+1),48000));
  assert.equal(parseInput(header+'0,0,0,0,0,0\n'.repeat(65536),48000).length,65536);
  require('../web/scoped-adder-kernels.js');
  const runtime=require('../web/scoped-adder-runtime.js'),identifier=profiles(entries())[0].id;
  assert.equal(renderFrames(identifier,runtime,parseInput(testCsv(),48000)).csv,renderFixture(identifier,runtime).csv);
});

test('actual page control flow invalidates asynchronous file results and requires reconfirmation',async()=>{
  const vm=require('node:vm'),fs=require('node:fs');
  const elements=new Map(),tasks=[];
  function element(id){
    if(elements.has(id))return elements.get(id);
    const e={disabled:false,value:'',files:[],checked:false,events:{},textContent:'',
      addEventListener(name,fn){this.events[name]=fn;},
      replaceChildren(...opts){this.value=opts[0]?.value??'';},
      removeAttribute(name){delete this[name];}};
    elements.set(id,e);return e;
  }
  const ctx=vm.createContext({document:{getElementById:element},window:{location:{protocol:'file:'}},
     Option:class{constructor(text,value){this.text=text;this.value=value;}},
     setTimeout:fn=>tasks.push(fn),TextDecoder});
  vm.runInContext(fs.readFileSync(require.resolve('../web/scoped-reference-data.js'),'utf8'),ctx);
  vm.runInContext(fs.readFileSync(require.resolve('../web/scoped-adder-kernels.js'),'utf8'),ctx);
  vm.runInContext(fs.readFileSync(require.resolve('../web/scoped-adder-runtime.js'),'utf8'),ctx);
  vm.runInContext(fs.readFileSync(require.resolve('../web/scoped-adder.js'),'utf8'),ctx);
  const selector=element('scoped-profile'),file=element('scoped-file'),rate=element('scoped-rate'),
    run=element('scoped-render-file'),fixture=element('scoped-render'),out=element('scoped-output-csv');
  assert.equal(selector.disabled,false);assert.equal(run.disabled,true);assert.equal(out.disabled,true);
  let finish;
  const validBytes=new TextEncoder().encode('in1,in2,in3,in4,in5,in6\n0,0,0,0,0,0\n');
  file.files=[{size:validBytes.length,arrayBuffer:()=>new Promise(resolve=>{finish=resolve;})}];
  file.events.change();assert.equal(run.disabled,true);
  rate.checked=true;rate.events.change();assert.equal(run.disabled,false);
  run.events.click();const pending=tasks.shift()();assert.equal(run.disabled,true);
  selector.value='adder-15-47000-47000-6800';selector.events.change();finish(validBytes.buffer);await pending;
  assert.equal(out.disabled,true);assert.equal(run.disabled,false);
  file.files=[{size:validBytes.length,arrayBuffer:async()=>validBytes.buffer}];
  file.events.change();run.events.click();await tasks.shift()();
  assert.equal(out.disabled,false);assert.match(element('scoped-render-status').textContent,/1 samples per output; latency 64/);
  const invalid=new TextEncoder().encode('in1,in2,in3,in4,in5,in6\n0,0,0,0,0,.11\n');
  file.files=[{size:invalid.length,arrayBuffer:async()=>invalid.buffer}];
  file.events.change();assert.equal(out.disabled,true);
  run.events.click();await tasks.shift()();assert.equal(out.disabled,true);
  assert.match(element('scoped-render-status').textContent,/refused/);
  rate.checked=false;rate.events.change();assert.equal(run.disabled,true);
  fixture.events.click();await tasks.shift()();assert.equal(out.disabled,false);
});
