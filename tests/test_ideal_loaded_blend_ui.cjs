const assert=require("node:assert/strict"),test=require("node:test"),vm=require("node:vm"),fs=require("node:fs");
test("local numerical UI refuses stale pending file, invalid input and recovers",async()=>{
 const elements=new Map();
 function element(id){
  if(elements.has(id))return elements.get(id);
  const e={disabled:false,valueAsNumber:.5,files:[],checked:false,events:{},textContent:"",
    addEventListener(name,fn){this.events[name]=fn;}};
  elements.set(id,e);return e;
 }
 const ctx=vm.createContext({document:{getElementById:element},window:{},TextDecoder,setTimeout});
 for(const name of ["ideal-loaded-blend-kernel.js","ideal-loaded-blend-runtime.js","scoped-signal-csv.js","ideal-loaded-blend-csv.js","ideal-loaded-blend.js"])
  vm.runInContext(fs.readFileSync(require.resolve("../web/"+name),"utf8"),ctx);
 const file=element("blend-file"),rate=element("blend-rate"),local=element("blend-file-render"),
   render=element("blend-render"),out=element("blend-output-csv"),f2=element("blend-f2"),status=element("blend-output");
 assert.equal(render.disabled,false);assert.equal(out.disabled,true);assert.equal(local.disabled,true);
 const good=new TextEncoder().encode("in1,in2,in3,in4\n.05,0,0,0\n");
 let resolve;
 file.files=[{size:good.length,arrayBuffer:()=>new Promise(r=>{resolve=r;})}];
 file.events.change();assert.equal(local.disabled,true);rate.checked=true;rate.events.change();assert.equal(local.disabled,false);
 const pending=local.events.click();f2.valueAsNumber=.75;f2.events.input();resolve(good.buffer);await pending;
 assert.equal(out.disabled,true);assert.equal(local.disabled,false);
 file.files=[{size:good.length,arrayBuffer:async()=>good.buffer}];file.events.change();await local.events.click();
 assert.equal(out.disabled,false);assert.match(status.textContent,/zero algorithmic latency/);
 const bad=new TextEncoder().encode("in1,in2,in3,in4\n.11,0,0,0\n");
 file.files=[{size:bad.length,arrayBuffer:async()=>bad.buffer}];file.events.change();await local.events.click();
 assert.equal(out.disabled,true);assert.match(status.textContent,/refused/);
 f2.valueAsNumber=1.1;f2.events.input();assert.equal(render.disabled,true);
 f2.valueAsNumber=.5;f2.events.input();await render.events.click();
 assert.equal(out.disabled,false);assert.match(status.textContent,/9600 samples/);
});
