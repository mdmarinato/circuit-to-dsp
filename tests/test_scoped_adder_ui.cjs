const assert=require('node:assert/strict');
const {test}=require('node:test');
const {profiles,commands}=require('../web/scoped-adder.js');
function entries(){
  return [12,15].flatMap(rail=>[[470,5600,100000],[4700,220000,82000],[47000,47000,6800]].map(b=>({
    id:'adder-'+rail+'-'+b.join('-'),rail_v:rail,source_load_ohm:b,inputs:6,outputs:2,
    all_jacks_plugged:true,base_rate_hz:48000,internal_rate_hz:384000,latency_samples:64,
    status:'scoped_reference',source_completeness:'partial',whole_circuit_DSP_qualified:false,
    plugin_qualified:false,physical_fidelity:'not_run'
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
