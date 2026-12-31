const test=require('node:test'),assert=require('node:assert/strict');
const {modelSourceFingerprint,createSourceCompletenessTracker}=require('../web/source-completeness.js');
const source={id:'rc-low-pass',name:'RC low-pass',source_completeness:'source_graph_verified',
  complete_source_kind:'authored-ideal',netlist:'R1 in out 10k\nC1 out 0 100n'};
const nodes=['0','in','out'];
const parts=[{n:'R1',k:'R',a:1,b:2,v:10000,v0:10000},{n:'C1',k:'C',a:2,b:0,v:1e-7,v0:1e-7}];
const fp=()=>modelSourceFingerprint(parts,nodes);
test('trusted original catalog binding only; title or resemblance cannot qualify',()=>{
 const tracker=createSourceCompletenessTracker(),f=fp();
 assert.equal(tracker.update(f).state,'unverified');
 tracker.bind({...source},[source],source.netlist,f);
 assert.equal(tracker.update(f).state,'unverified');
 tracker.bind(source,[source],source.netlist+'\n',f);
 assert.equal(tracker.update(f).state,'unverified');
 tracker.bind(source,[source],source.netlist,f);
 assert.equal(tracker.update(f).state,'verified');
 assert.match(tracker.update(f).text,/Hardware unmeasured/);
 tracker.reset();
 assert.equal(tracker.update(f).state,'unverified');
});
test('exact edit invalidates permanently; reloading original is required',()=>{
 const tracker=createSourceCompletenessTracker(),f=fp();
 tracker.bind(source,[source],source.netlist,f);
 parts[0].v=10001;assert.equal(tracker.update(fp()).state,'modified');
 parts[0].v=10000;assert.equal(tracker.update(fp()).state,'modified');
 tracker.bind(source,[source],source.netlist,fp());
 assert.equal(tracker.update(fp()).state,'verified');
 assert.equal(tracker.update(fp(),false).state,'modified');
});
test('fingerprint includes numbered pins, model and raw values; rejects invalid values',()=>{
 const original=fp(),mutated=structuredClone(parts);
 mutated[0].a=0;assert.notEqual(modelSourceFingerprint(mutated,nodes),original);
 mutated[0].v=NaN;assert.equal(modelSourceFingerprint(mutated,nodes),null);
 const d=[{n:'D1',k:'D',a:1,b:0,model:'dsi'}];
 assert.notEqual(modelSourceFingerprint(d,nodes),modelSourceFingerprint([{...d[0],model:'dge'}],nodes));
 const a=[{n:'O1',k:'O',o:2,a:1,b:0}];
 assert.notEqual(modelSourceFingerprint(a,nodes),modelSourceFingerprint([{...a[0],a:0,b:1}],nodes));
});
test('partial scope not promoted and unknown proof origin rejected',()=>{
 const tracker=createSourceCompletenessTracker();
 const part={...source,source_completeness:'partial'};
 tracker.bind(part,[part],part.netlist,fp());assert.equal(tracker.update(fp()).state,'partial');
 const unknown={...source,complete_source_kind:'made-up'};
 tracker.bind(unknown,[unknown],unknown.netlist,fp());assert.equal(tracker.update(fp()).state,'unverified');
});
test('authored text evidence explicitly nominal and changed contact graph is unverified',()=>{
 const tracker=createSourceCompletenessTracker(),f=fp();
 const text={...source,complete_source_kind:'authored-text'};
 tracker.bind(text,[text],text.netlist,f);
 assert.equal(tracker.update(f).state,'verified');
 assert.match(tracker.update(f).text,/text definition.*nominal/);
 const changed=[...structuredClone(parts),{n:'RLOAD',k:'R',a:2,b:0,v:22000,v0:22000}];
 assert.equal(tracker.update(modelSourceFingerprint(changed,nodes)).state,'modified');
 tracker.reset();
 assert.equal(tracker.update(f).state,'unverified');
});
