const assert=require('node:assert/strict');const {test}=require('node:test');
const {validate,commands}=require('../web/scoped-bus-driver.js');require('../web/scoped-bus-driver-data.js');
const data=globalThis.scopedBusDriverDownloads;
test('exact 32 fixed references, six observations and exact commands',()=>{
 const p=validate(data);assert.equal(p.size,32);
 assert.equal(commands('bus-driver-12-11-0-1000').run,'python scripts/run_scoped_bus_driver.py --rail 12 --jacks 1 1 --switch 0 --source-ohm 1000 --rate 48000 --input build/input.csv --out build/bus-driver-run');
 assert.equal(p.get('bus-driver-12-00-0-0').evidence.max_gain_error_db,null);
 assert.throws(()=>commands('unknown'));
});
test('missing, duplicated, relabeled, invented active or power qualification refused',()=>{
 const mutations=[d=>d.profiles.pop(),d=>d.profiles[0].actual_power_qualified=true,d=>d.profiles[0].bus_interaction_qualified=true,
  d=>d.profiles[0].sustained_evidence.max_gain_error_db=0,d=>d.profiles[0].output_observations.reverse(),
  d=>d.profiles[0].bench_load_ohm.buscv=0,d=>d.profiles[0].switch_closed=true,d=>d.profiles[1]=d.profiles[0],d=>d.source_archive_sha256='0'.repeat(64)];
 for(const mutate of mutations){const copy=structuredClone(data);mutate(copy);assert.throws(()=>validate(copy));}
});
test('exact local JS identity and independent analog evidence for all 32 conditions',()=>{
 const {validateRuntime}=require('../web/scoped-bus-driver.js');
 require('../web/scoped-bus-driver-kernels.js');require('../web/scoped-bus-driver-runtime-evidence.js');
 const items=validate(data),bank=globalThis.scopedBusDriverKernelBank,e=globalThis.scopedBusDriverRuntimeEvidence;
 assert.equal(validateRuntime(items,bank,e).size,32);
 for(const mutate of [v=>v.actual_power_qualified=true,v=>v.bus_interaction_qualified=true,v=>v.profiles['bus-driver-12-00-0-0'].max_gain_error_db=0,
  v=>v.profiles['bus-driver-12-11-0-0'].source_sha256='0'.repeat(64),v=>v.profiles['bus-driver-12-11-0-0'].js_sha256='0'.repeat(64)]){
   const changed=structuredClone(e);mutate(changed);assert.throws(()=>validateRuntime(items,bank,changed));
 }
});
test('actual UI stale file, fixed terminal relations, six measurements and refusal/recovery',async()=>{
 const vm=require('node:vm'),fs=require('node:fs'),elements=new Map(),tasks=[];
 const defaults={'bus-rail':'12','bus-cv':'1','bus-gate':'1','bus-switch':'0','bus-source':'0'};
 function element(id){
   if(elements.has(id))return elements.get(id);
   const e={disabled:false,value:defaults[id]??'',files:[],checked:false,events:{},textContent:'',
      addEventListener(name,fn){this.events[name]=fn;},removeAttribute(name){delete this[name];}};
   elements.set(id,e);return e;
 }
 const ctx=vm.createContext({document:{getElementById:element},window:{},TextDecoder,setTimeout:fn=>tasks.push(fn)});
 for(const name of ['scoped-bus-driver-data.js','scoped-bus-driver-kernels.js','scoped-bus-driver-runtime.js','scoped-bus-driver-runtime-evidence.js','scoped-signal-csv.js','scoped-bus-driver.js'])
   vm.runInContext(fs.readFileSync(require.resolve('../web/'+name),'utf8'),ctx);
 const file=element('bus-file'),rate=element('bus-rate'),run=element('bus-file-render'),
   fixture=element('bus-render'),out=element('bus-output-csv'),closed=element('bus-switch');
 assert.equal(fixture.disabled,false);assert.equal(out.disabled,true);assert.equal(run.disabled,true);
 let finish;const good=new TextEncoder().encode('in1,in2\n.03,.02\n'+'0,0\n'.repeat(255));
 file.files=[{size:good.length,arrayBuffer:()=>new Promise(resolve=>{finish=resolve;})}];
 file.events.change();rate.checked=true;rate.events.change();assert.equal(run.disabled,false);
 run.events.click();const pending=tasks.shift()();closed.value='1';closed.events.change();finish(good.buffer);await pending;
 assert.equal(out.disabled,true);assert.equal(run.disabled,false);
 file.files=[{size:good.length,arrayBuffer:async()=>good.buffer}];file.events.change();run.events.click();await tasks.shift()();
 assert.equal(out.disabled,false);assert.match(element('bus-render-status').textContent,/latency 64 samples retained/);
 assert.equal(element('bus-results').textContent.split('\n').length,6);
 closed.value='0';closed.events.change();assert.equal(out.disabled,true);assert.equal(element('bus-results').textContent,'');
 run.events.click();await tasks.shift()();assert.match(element('bus-results').textContent,/buscv: peak 0\.0000e\+0 V/);
 const bad=new TextEncoder().encode('in1,in2\n.11,0\n');file.files=[{size:bad.length,arrayBuffer:async()=>bad.buffer}];
 file.events.change();assert.equal(out.disabled,true);run.events.click();await tasks.shift()();assert.equal(out.disabled,true);
 assert.match(element('bus-render-status').textContent,/refused/);
 rate.checked=false;rate.events.change();assert.equal(run.disabled,true);
 fixture.events.click();await tasks.shift()();assert.equal(out.disabled,false);
});
