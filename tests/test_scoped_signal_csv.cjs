const assert=require('node:assert/strict');const {test}=require('node:test');
const u=require('../web/scoped-signal-csv.js');
test('coherent two-input synthetic fixture, exact bounded CSV roundtrip',()=>{
 const x=u.fixture();assert.deepEqual(x,u.fixture());assert.equal(x.length,9600);
 assert.ok(x.every(r=>r.length===2&&r.every(v=>Number.isFinite(v)&&Math.abs(v)<=.04)));
 assert.deepEqual(u.parse(u.csv(x,2),2,48000),x);
 assert.deepEqual(u.parse('in1,in2,in3,in4,in5,in6\n0,0,0,0,0,0\n',6,48000),[[0,0,0,0,0,0]]);
});
test('explicit rate and plain exact frame grammar fail closed',()=>{
 const good='in1,in2\n.1,-.1\n';assert.deepEqual(u.parse(good,2,48000),[[.1,-.1]]);
 assert.throws(()=>u.parse(good,2,44100));assert.throws(()=>u.parse(good,6,48000));
 for(const s of ['in1,in2\n','in1,in2\n0,0,0\n','in1,in2\n0,NaN\n','in1,in2\n0,.11\n','in1,in2\n0,"0"\n','in1,in2\n0, 0\n','in1,in2\n0,é\n','in1,in2\n0,0\n\n','in1,in2\n'+'0,0\n'.repeat(65537)])assert.throws(()=>u.parse(s,2,48000));
});
test('actual two-output summary retains latency and refuses malformed output',()=>{
 require('../web/scoped-attenuverter-kernels.js');const h=require('../web/scoped-attenuverter-runtime.js');
 const x=u.fixture(),id='attenuverter-12-111-1-9';
 const r=u.render(h,id,x,2);assert.equal(r.frames,9600);assert.equal(r.latency,64);
 assert.equal(r.csv.trimEnd().split('\n').length,9601);
 assert.ok(r.peak.every(v=>v>0&&v<.1));assert.ok(r.rms.every(v=>v>0));
 const idle=u.render(h,'attenuverter-12-000-1-9',x,2);assert.deepEqual(idle.peak,[0,0]);assert.deepEqual(idle.rms,[0,0]);
 assert.throws(()=>u.render({render:()=>[[NaN,0]]},id,[[0,0]],2));
 assert.throws(()=>u.render({render:()=>[[1e308,1e308]]},id,[[0,0]],2));
 assert.throws(()=>u.render(h,id,[[0]],2));
});
test('six named Bus Driver observations and exact fixed fixture, retains separate terminal aliases',()=>{
 require('../web/scoped-bus-driver-kernels.js');const h=require('../web/scoped-bus-driver-runtime.js');
 const x=u.fixture('bus-driver'),names=['cvfront','cvbusbuffer','gatefront','gatebusbuffer','buscv','busgate'];
 assert.equal(x.length,9600);assert.deepEqual(u.parse(u.csv(x,2),2,48000),x);
 const a=u.render(h,'bus-driver-12-11-0-1000',x,2,names);
 assert.equal(a.csv.split('\n')[0],names.join(','));assert.equal(a.peak.length,6);
 assert.ok(a.peak.slice(0,4).every(v=>v>0));assert.deepEqual(a.peak.slice(4),[0,0]);
 const b=u.render(h,'bus-driver-12-11-1-1000',x,2,names);
 assert.equal(b.peak[4],b.peak[1]);assert.equal(b.peak[5],b.peak[3]);
 assert.throws(()=>u.render(h,'bus-driver-12-11-1-1000',x,2,['out1','out2']));
 assert.throws(()=>u.render(h,'bus-driver-12-11-1-1000',x,2,names.slice().reverse()));
 assert.throws(()=>u.fixture('unknown'));
});
