/* Silent hosted Studio smoke for topology-only switch report ownership. */
const a=require('node:assert/strict'),fs=require('node:fs'),{createHash}=require('node:crypto');
const {launchFactoryBrowser}=require('./factory_browser.cjs');
const [urlRoot, fixture]=process.argv.slice(2);
a.ok(urlRoot && ['127.0.0.1','localhost'].includes(new URL(urlRoot).hostname) && fixture);
const input=fs.readFileSync(fixture);
const digest=x=>createHash('sha256').update(x).digest('hex');
const variant=Buffer.from(input.toString().replace('53n','67n'));
const bad=Buffer.from(input.toString().replace('IC=0.4','IC=3.5'));
(async()=>{const b=await launchFactoryBrowser();try{for(const url of [new URL('/',urlRoot).href,new URL('/circuit2vult/',urlRoot).href]){
 const p=await b.newPage({acceptDownloads:true}), wire=[], errors=[];
 p.on('pageerror',e=>errors.push(e));p.on('request',r=>{if(r.method()==='POST')wire.push(r.url())});
 await p.addInitScript(()=>{
   const fetchOrig=window.fetch, subtle=crypto.subtle, digestOrig=subtle.digest.bind(subtle);
   window.hold={json:false,sha:false,mutate:false,queued:[],released:0};
   const wait=()=>new Promise(resolve=>hold.queued.push(()=>{hold.released++;resolve()}));
   window.fetch=async (...args)=>{
     const response=await fetchOrig(...args);
     if(!String(args[0]).endsWith('/circuit-graph')) return response;
     const old=response.json.bind(response);
     response.json=async ()=>{
       const body=await old();if(hold.json){hold.json=false;await wait();}
       if(hold.mutate&&body.native_switch_inspection){hold.mutate=false;body.native_switch_inspection.source_sha256='0'.repeat(64);}
       return body;
     };
     return response;
   };
   subtle.digest=async (...args)=>{if(hold.sha){hold.sha=false;await wait();}return digestOrig(...args);};
 });
 p.setDefaultTimeout(10000);
 await p.goto(url);
 await p.evaluate(()=>{
   const open=window.openFile;
   window.finishedUploads=[];
   window.openFile=async file=>{
     try{return await open(file);}
     finally{finishedUploads.push(file.name);}
   };
 });
 const active=()=>p.evaluate(()=>[document.querySelector('#current').textContent,document.querySelector('#net').value]);
 const before=await active();
 const file=p.locator('#file'), save=p.locator('#save-graph'), status=p.locator('#import-status');
 const choose=(name,buffer)=>file.setInputFiles({name,mimeType:'text/plain',buffer});
 const state=x=>p.locator('#import-status[data-state="'+x+'"]').waitFor();
 const blocked=async()=>a.deepEqual(await save.evaluate(el=>[el.hidden,el.onclick]),[true,null]);
 const arm=key=>p.evaluate(key=>hold[key]=true,key);
 const paused=()=>p.waitForFunction(()=>hold.queued.length>0);
 const release=async name=>{
   await p.evaluate(()=>hold.queued.shift()());
   await p.waitForFunction(name=>finishedUploads.includes(name),name);
 };
 const saved=async()=>{
   const [d]=await Promise.all([p.waitForEvent('download'),p.keyboard.press('Enter')]);
   a.equal(d.suggestedFilename(),'switch-inspection.json');
   return JSON.parse(fs.readFileSync(await d.path(),'utf8'));
 };
 await p.locator('#convert-file').focus(); await choose('first.cir',input); await state('inspected');
 a.equal(await p.evaluate(()=>document.activeElement.id),'import-title');
 await p.keyboard.press('Tab'); a.equal(await p.evaluate(()=>document.activeElement.id),'save-graph');
 a.equal((await saved()).source_sha256,digest(input));
 await arm('json'); await choose('delayed.cir',input); await paused(); await blocked();
 await choose('second.cir',variant); await state('inspected'); await release('delayed.cir');
 a.match(await p.locator('#import-file').textContent(),/second.cir/);
 await save.focus(); a.equal((await saved()).source_sha256,digest(variant));
 await arm('sha'); await choose('digest-pending.cir',input); await paused(); await blocked();
 await choose('last.cir',variant); await state('inspected'); await release('digest-pending.cir');
 await save.focus(); a.equal((await saved()).source_sha256,digest(variant));
 await arm('sha'); await choose('cancel-me.cir',input); await paused(); await blocked();
 await p.locator('#cancel-upload').focus(); await p.keyboard.press('Enter'); await state('canceled');
 a.equal(await p.evaluate(()=>document.activeElement.id),'convert-file');
 await release('cancel-me.cir'); await blocked(); await state('canceled');
 await arm('mutate'); await choose('bad-hash.cir',input);
 await p.locator('#msg').getByText(/did not match the uploaded file/).waitFor(); await blocked();
 await choose('last.cir',variant); await state('inspected');
 await choose('failed.cir',bad); await state('failed'); await blocked();
 a.deepEqual(await active(),before);a.deepEqual(errors,[]);a.ok(wire.length>=8);
 a.ok(wire.every(url=>url.endsWith('/circuit-graph')));
 console.log('PASS',url,'held JSON/SHA latest; SHA cancel; wrong digest; refused input; keyboard report access; no export; prior workspace unchanged');
 await p.close();
}}finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1});
