const {test}=require("node:test");
const assert=require("node:assert/strict");
const {driveProcessor}=require("../web/compressor-wav.js");
const {create}=require("../web/drive-wav-client.js");
const model={kind:"generated_drive",resistance_ohms:4700,isat_amperes:2e-9,
  emission_coefficient:1.8,temperature_c:27,processing:"first_order_adaa"};

test("ADAA averages both sides of a zero crossing instead of applying raw transfer",()=>{
  const x=30000/32768, run=driveProcessor(model);
  assert.ok(run(x)>.3);
  assert.ok(run(-x)===0);
  assert.ok(run(x)===0);
  assert.ok(run(-x)===0);
  assert.ok(run(0)<-.15);
  assert.ok(run(0)===0);
  for(const patch of [{temperature_c:25},{processing:"raw"},{isat_amperes:NaN},
    {resistance_ohms:9},{emission_coefficient:4}])
    assert.throws(()=>driveProcessor({...model,...patch}),/parameters/);
});

test("midpoint at 32 PCM steps and antiderivative secant at 33",()=>{
  // Independent Simpson integral of the static transfer over the interval.
  const raw=x=>driveProcessor(model)(x);
  for(const from of [16000,-16000]){
    for(const delta of [-33,-32,32,33]){
      const x=from/32768, y=(from+delta)/32768;
      const mid=raw((x+y)/2);
      const integrated=(raw(x)+4*mid+raw(y))/6;
      assert.ok(Math.abs(mid-integrated)>1e-9);
      const next=driveProcessor(model);
      assert.equal(next(x),raw(x));
      const actual=next(y);
      assert.ok(Math.abs(actual-(Math.abs(delta)===32?mid:integrated))<1e-10);
    }
  }
});

function fakeWorkers(timeout){
  const workers=[];
  const client=create(()=>{
    const worker={events:[],postMessage(value){this.events.push(value);},
      terminate(){this.dead=true;},
      emit(data){this.onmessage({data});}};
    workers.push(worker);return worker;
  },timeout);
  const run=(callback=()=>{})=>client.run(new ArrayBuffer(44),model,callback);
  return {client,workers,run};
}
test("only the current job can update progress or settle; cancel keeps warmed worker",async()=>{
  const {client,workers,run}=fakeWorkers(1000), progress=[];
  client.warm();
  const first=run(x=>progress.push(x));
  const w=workers[0], firstId=w.events[0].id;
  const rejection=assert.rejects(first,/canceled/);
  const second=run(x=>progress.push(x));
  await rejection;
  const secondId=w.events.at(-1).id;
  assert.deepEqual(w.events[1],{type:"cancel",id:firstId});
  w.emit({type:"progress",id:firstId,percent:5});
  w.emit({type:"failed",id:firstId,message:"stale"});
  w.emit({type:"complete",id:firstId});
  w.emit({type:"progress",id:secondId,percent:20});
  w.emit({type:"complete",id:secondId,duration:1});
  assert.equal((await second).duration,1);
  assert.deepEqual(progress,[20]);
  assert.equal(workers.length,1);
});

test("failed or timed-out worker is released, and the next WAV can retry cleanly",async()=>{
  const {workers,run}=fakeWorkers(20);
  const first=run();
  workers[0].onerror();
  await assert.rejects(first,/unavailable/);
  assert.ok(workers[0].dead);
  await assert.rejects(run(),/too long/);
  assert.ok(workers[1].dead);
  const third=run(), last=workers[2];
  workers[1].onerror();
  last.emit({type:"complete",id:last.events[0].id,duration:2});
  assert.equal((await third).duration,2);
});
