const assert=require('node:assert/strict');
const {test}=require('node:test');
const {validate,commands}=require('../web/scoped-attenuverter.js');
require('../web/scoped-attenuverter-data.js');
const data=globalThis.scopedAttenuverterDownloads;
test('all exact fixed choices, scope and executable commands',()=>{
 const items=validate(data);assert.equal(items.size,48);
 assert.equal(commands('attenuverter-12-110-1-9').run,'python scripts/run_scoped_attenuverter.py --rail 12 --jacks 1 1 0 --gain-fractions 0.1 0.9 --rate 48000 --input build/input.csv --out build/attenuverter-run');
 assert.throws(()=>commands('unknown'));
 const idle=items.get('attenuverter-12-000-5-5').evidence;
 assert.equal(idle.active_total,0);assert.equal(idle.max_gain_error_db,null);
});
test('scope, duplicate, idle-only invented zero and invalid evidence fail closed',()=>{
 const changes=[d=>d.profiles.pop(),d=>d.profiles[0].whole_circuit_DSP_qualified=true,d=>d.profiles[0].gain_resistance_fractions=[.2,.8],
  d=>d.profiles[0].external_output_load_ohm[0]=100000,d=>d.profiles[0].sustained_evidence.max_gain_error_db=0,
  d=>d.profiles[0].sustained_evidence.active_passed=1,d=>d.profiles[0].physical_fidelity='pass',
  d=>d.source_archive_sha256='0'.repeat(64),d=>d.profiles[1]=d.profiles[0]];
 for(const mutate of changes){const d=structuredClone(data);mutate(d);assert.throws(()=>validate(d));}
});

test('all exact local JS identities and actual per-choice runtime evidence, fail closed',()=>{
 const {validateRuntime}=require('../web/scoped-attenuverter.js');
 require('../web/scoped-attenuverter-kernels.js');require('../web/scoped-attenuverter-runtime-evidence.js');
 const items=validate(data),bank=globalThis.scopedAttenuverterKernelBank,e=globalThis.scopedAttenuverterRuntimeEvidence;
 assert.equal(validateRuntime(items,bank,e).size,48);
 for(const mutate of [
   v=>v.profiles['attenuverter-12-000-1-9'].max_gain_error_db=0,
   v=>v.profiles['attenuverter-12-111-1-9'].source_sha256='0'.repeat(64),
   v=>v.profiles['attenuverter-12-111-1-9'].js_sha256='0'.repeat(64),
   v=>v.profiles['attenuverter-12-111-1-9'].max_phase_error_deg=.1,
   v=>v.physical_fidelity='pass'
 ]){const changed=structuredClone(e);mutate(changed);assert.throws(()=>validateRuntime(items,bank,changed));}
});

test('actual UI stale file rejection, fixed topology switching, refusal and local fixture recovery',async()=>{
 const vm=require('node:vm'),fs=require('node:fs'),elements=new Map(),tasks=[];
 const defaults={'atten-rail':'12','atten-j1':'1','atten-j3':'1','atten-j2':'1','atten-fractions':'1-9'};
 function element(id){
   if(elements.has(id))return elements.get(id);
   const e={disabled:false,value:defaults[id]??'',files:[],checked:false,events:{},textContent:'',
      addEventListener(name,fn){this.events[name]=fn;},removeAttribute(name){delete this[name];}};
   elements.set(id,e);return e;
 }
 const ctx=vm.createContext({document:{getElementById:element},window:{},TextDecoder,
    setTimeout:fn=>tasks.push(fn)});
 for(const name of ['scoped-attenuverter-data.js','scoped-attenuverter-kernels.js','scoped-attenuverter-runtime.js','scoped-attenuverter-runtime-evidence.js','scoped-signal-csv.js','scoped-attenuverter.js'])
   vm.runInContext(fs.readFileSync(require.resolve('../web/'+name),'utf8'),ctx);
 const file=element('atten-file'),rate=element('atten-rate'),run=element('atten-file-render'),
       fixture=element('atten-render'),out=element('atten-output-csv'),j3=element('atten-j3');
 assert.equal(fixture.disabled,false);assert.equal(out.disabled,true);assert.equal(run.disabled,true);
 let finish;const good=new TextEncoder().encode('in1,in2\n0,.05\n');
 file.files=[{size:good.length,arrayBuffer:()=>new Promise(resolve=>{finish=resolve;})}];
 file.events.change();assert.equal(run.disabled,true);rate.checked=true;rate.events.change();assert.equal(run.disabled,false);
 run.events.click();const pending=tasks.shift()();j3.value='0';j3.events.change();finish(good.buffer);await pending;
 assert.equal(out.disabled,true);assert.equal(run.disabled,false);
 file.files=[{size:good.length,arrayBuffer:async()=>good.buffer}];file.events.change();run.events.click();await tasks.shift()();
 assert.equal(out.disabled,false);assert.match(element('atten-render-status').textContent,/latency 64 samples retained/);
 const bad=new TextEncoder().encode('in1,in2\n.11,0\n');file.files=[{size:bad.length,arrayBuffer:async()=>bad.buffer}];
 file.events.change();assert.equal(out.disabled,true);run.events.click();await tasks.shift()();assert.equal(out.disabled,true);
 assert.match(element('atten-render-status').textContent,/refused/);
 rate.checked=false;rate.events.change();assert.equal(run.disabled,true);
 fixture.events.click();await tasks.shift()();assert.equal(out.disabled,false);
});
