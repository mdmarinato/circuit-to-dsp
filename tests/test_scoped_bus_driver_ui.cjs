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
