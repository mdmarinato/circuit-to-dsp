/* Real Chromium signal-graph stress for the loopback-only experiment. */
const assert = require("node:assert/strict");
const {launchFactoryBrowser} = require("./factory_browser.cjs");
const base = new URL(process.argv[2]);
assert.equal(base.hostname, "127.0.0.1", "loopback only");
const template = "fixtures/factory/schmitt-oscillator.cir";
const variant = "fixtures/factory/schmitt-off-center.cir";

(async()=>{
  const browser=await launchFactoryBrowser();
  try {
    for(const mount of ["","/circuit2vult"]){
      const url=new URL(mount+"/?schmitt=worklet",base).href;
      const cases=[];
      for(const scenario of ["live","cancel","fallback","timeout","processorerror"]){
        const page=await browser.newPage();
        page.setDefaultTimeout(12000);
        const errors=[];
        page.on("pageerror", error=>errors.push(error.message));
        await page.addInitScript(scenario=>{
          const add=AudioWorklet.prototype.addModule;
          window.synthProbe={loads:0, oscillators:0, meters:[],worklets:[],posted:[]};
          AudioWorklet.prototype.addModule=function(...args){
            const p=window.synthProbe;
            p.loads++;
            if(scenario==="fallback")return Promise.reject(Error("injected module failure"));
            if(scenario==="timeout" || scenario==="cancel"){
              return new Promise(resolve=>{
                p.finishModule=()=>{const complete=add.apply(this,args);resolve(complete);return complete;};
              });
            }
            return add.apply(this,args);
          };
          const Node=window.AudioWorkletNode;
          window.AudioWorkletNode=class extends Node {
            constructor(...args){
              super(...args);
              window.synthProbe.worklets.push(this);
              const post=this.port.postMessage.bind(this.port);
              this.port.postMessage=(command,...rest)=>{
                window.synthProbe.posted.push([command.type, command.midi]);
                return post(command,...rest);
              };
            }
          };
          const createGain=AudioContext.prototype.createGain;
          const oscillator=AudioContext.prototype.createOscillator;
          AudioContext.prototype.createGain=function(){
            const gain=createGain.call(this), meter=this.createAnalyser();
            meter.fftSize=1024;
            gain.connect(meter);
            window.synthProbe.meters.push(meter);
            return gain;
          };
          AudioContext.prototype.createOscillator=function(...args){
            window.synthProbe.oscillators++;
            return oscillator.apply(this,args);
          };
          const frames=new Float32Array(1024);
          window.synthEnergy=()=>window.synthProbe.meters.reduce((maximum,meter)=>{
            meter.getFloatTimeDomainData(frames);
            const power=frames.reduce((s,x)=>s+x*x,0)/frames.length;
            return Math.max(maximum,power);
          },0);
          window.measureSynth=()=>{
            function start(event){
              if(event.code!=="KeyA")return;
              document.removeEventListener("keydown",start,true);
              const t=performance.now();
              function step(){
                if(window.synthEnergy()>1e-4)window.synthProbe.signalMs=performance.now()-t;
                else if(performance.now()-t<3000)requestAnimationFrame(step);
              }
              requestAnimationFrame(step);
            }
            delete window.synthProbe.signalMs;
            document.addEventListener("keydown",start,true);
          };
        },scenario);
        await page.goto(url);
        const keys=page.getByRole("group",{name:"Schmitt keyboard"});
        const status=page.locator("[data-keys-status]");
        const panel=page.locator("#generated-keys");
        const upload=path=>page.locator("#file").setInputFiles(path);
        const silent=()=>page.waitForFunction(()=>window.synthEnergy()<1e-10);
        const sounds=()=>page.waitForFunction(()=>window.synthEnergy()>1e-4);
        const stableSilence=()=>page.evaluate(async()=>{
          for(let i=0;i<4;i++){
            await new Promise(resolve=>requestAnimationFrame(resolve));
            if(window.synthEnergy()>=1e-10)throw Error("Audio restarted after Stop.");
          }
        });
        const note=label=>status.getByText(label,{exact:true}).waitFor();
        const counts=()=>page.evaluate(()=>({loads:synthProbe.loads,
          worklets:synthProbe.worklets.length, oscillators:synthProbe.oscillators}));
        await upload(template);
        await keys.waitFor();
        let cold, warm;
        if(scenario==="cancel"){
          // Replace the circuit before the first module fetch has resolved.
          await keys.focus();
          await page.keyboard.down("a");
          await page.waitForFunction(()=>typeof synthProbe.finishModule==="function");
          const imported=page.waitForResponse(r=>r.ok() && r.url().endsWith("/circuit-graph"));
          await upload(variant);
          await imported;
          await page.keyboard.up("a");
          await keys.waitFor();
          await keys.focus();
          await page.keyboard.down("s");
          await page.evaluate(()=>synthProbe.finishModule());
          await note("D4");
          await sounds();
          assert.equal(await keys.getByRole("button",{name:"C4 (A)",exact:true})
            .getAttribute("aria-pressed"),"false");
          assert.deepEqual(await page.evaluate(()=>synthProbe.posted.filter(e=>e[0]==="note")),
            [["note",62]],"only the new circuit's requested D4 is sent");
          await page.keyboard.up("s");await silent();await stableSilence();
          assert.deepEqual(await counts(),{loads:1,worklets:1,oscillators:0});
        }else if(scenario==="fallback" || scenario==="timeout"){
          await keys.focus();
          await page.evaluate(()=>measureSynth());
          await page.keyboard.down("a");
          await note("C4 (compatibility audio)");
          await sounds();
          cold=await page.evaluate(()=>synthProbe.signalMs ?? null);
          assert.equal(await panel.getAttribute("data-keys-engine"),"compatibility");
          if(scenario==="timeout")await page.evaluate(()=>synthProbe.finishModule());
          await page.keyboard.up("a");await silent();await stableSilence();
          assert.deepEqual(await counts(),{loads:1,worklets:0,oscillators:1});
        }else{
          await keys.focus();
          await page.evaluate(()=>measureSynth());
          await page.keyboard.down("a");
          await note("C4");await sounds();
          cold=await page.waitForFunction(()=>synthProbe.signalMs).then(x=>x.jsonValue());
          assert.equal(await panel.getAttribute("data-keys-engine"),"worklet");
          if(scenario==="processorerror"){
            await page.evaluate(()=>synthProbe.worklets[0].dispatchEvent(new Event("processorerror")));
            await note("Experimental audio stopped. Press a key to use compatibility audio.");
            await silent();await page.keyboard.up("a");
            await keys.focus();await page.keyboard.down("a");
            await note("C4 (compatibility audio)");await sounds();
            await page.keyboard.up("a");await silent();
            assert.deepEqual(await counts(),{loads:1,worklets:1,oscillators:1});
          }else{
            // Rapid overlapping notes, release, then a pending-note-free panic.
            await page.keyboard.down("s");await page.keyboard.down("d");await note("E4");
            await page.keyboard.up("d");await note("D4");
            await page.keyboard.up("s");await note("C4");
            await page.keyboard.up("a");await silent();
            await page.evaluate(()=>measureSynth());
            await page.keyboard.down("a");await sounds();
            warm=await page.waitForFunction(()=>synthProbe.signalMs).then(x=>x.jsonValue());
            await page.keyboard.press("Escape");await page.keyboard.up("a");await silent();await stableSilence();
            // Screen tap keeps its normal bounded duration after startup.
            await keys.getByRole("button",{name:"D4 (S)",exact:true}).click();
            await note("D4");await sounds();
            await page.waitForFunction(()=>!document.querySelector("#generated-keys [aria-pressed=true]"));
            await silent();
            assert.deepEqual(await counts(),{loads:1,worklets:1,oscillators:0});
          }
        }
        assert.deepEqual(errors,[]);
        cases.push({scenario, cold_gesture_to_digital_meter_ms:cold,
          warm_gesture_to_digital_meter_ms:warm, ...await counts()});
        await page.close();
      }
      console.log(JSON.stringify({browser:browser.version(), mount, scope:"local_digital_graph",
        physical_output_measured:false, cases},null,2));
    }
  } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
