const assert=require("node:assert/strict"),test=require("node:test"),vm=require("node:vm"),fs=require("node:fs");
test("explicit load, stale asynchronous local file refusal and recovery",async()=>{
 const elements=new Map();
 function element(id){
  if(elements.has(id))return elements.get(id);
  const e={disabled:false,value:"",files:[],checked:false,events:{},textContent:"",
    addEventListener(name,fn){this.events[name]=fn;}};
  elements.set(id,e);return e;
 }
 const ctx=vm.createContext({document:{getElementById:element},window:{},TextDecoder,setTimeout});
 for(const name of ["ideal-balanced-coupling-kernels.js","ideal-balanced-coupling-runtime.js","scoped-signal-csv.js","ideal-balanced-coupling-csv.js","ideal-balanced-coupling.js"])
  vm.runInContext(fs.readFileSync(require.resolve("../web/"+name),"utf8"),ctx);
 const file=element("balanced-file"),rate=element("balanced-rate"),local=element("balanced-file-render"),
   render=element("balanced-render"),out=element("balanced-output-csv"),load=element("balanced-load"),status=element("balanced-output");
 assert.equal(render.disabled,true);assert.equal(out.disabled,true);assert.equal(local.disabled,true);
 load.value="600";load.events.change();assert.equal(render.disabled,false);
 const good=new TextEncoder().encode("in1\n0\n.05\n");
 let resolve;
 file.files=[{size:good.length,arrayBuffer:()=>new Promise(r=>{resolve=r;})}];
 file.events.change();assert.equal(local.disabled,true);rate.checked=true;rate.events.change();assert.equal(local.disabled,false);
 const pending=local.events.click();load.value="2000";load.events.change();resolve(good.buffer);await pending;
 assert.equal(out.disabled,true);assert.equal(local.disabled,false);
 file.files=[{size:good.length,arrayBuffer:async()=>good.buffer}];file.events.change();await local.events.click();
 assert.equal(out.disabled,false);assert.match(status.textContent,/load 2000 Ω/);
 const bad=new TextEncoder().encode("in1\n.01\n");
 file.files=[{size:bad.length,arrayBuffer:async()=>bad.buffer}];file.events.change();await local.events.click();
 assert.equal(out.disabled,true);assert.match(status.textContent,/refused/);
 load.value="601";load.events.change();assert.equal(render.disabled,true);
 load.value="100000";load.events.change();await render.events.click();
 assert.equal(out.disabled,false);assert.match(status.textContent,/19200 samples/);
 rate.checked=false;rate.events.change();assert.equal(out.disabled,true);assert.equal(local.disabled,true);
});
