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
