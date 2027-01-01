/* Local-only numerical UI, revision-fenced asynchronous files and downloads. */
(function(){
  "use strict";
  const runtime=globalThis.idealLoadedBlendRuntime,io=globalThis.idealLoadedBlendCsv;
  const byId=id=>document.getElementById(id);
  const controls=[byId("blend-f1"),byId("blend-f2")],file=byId("blend-file"),rate=byId("blend-rate");
  const fixture=byId("blend-test-csv"),render=byId("blend-render"),local=byId("blend-file-render"),
    output=byId("blend-output-csv"),status=byId("blend-output");
  const ready=runtime?.id==="ideal-loaded-blend-100k-load-v1"&&
    runtime.sourceSha256==="d6a3561cedde5543ce565b9a89e9d82246b57ba38e15310632877c87b11cd783"&&
    typeof io?.run==="function"&&typeof io?.fixture==="function";
  let revision=0,result=null,busy=false;
  const positions=()=>controls.map(c=>c.valueAsNumber);
  const valid=p=>p.every(v=>Number.isFinite(v)&&v>=0&&v<=1);
  function update(){
    const permitted=ready&&valid(positions())&&!busy;
    fixture.disabled=!permitted;render.disabled=!permitted;
    local.disabled=!permitted||file.files?.length!==1||!rate.checked;
    output.disabled=!result||busy;
  }
  function clear(message){revision++;result=null;busy=false;status.textContent=message;update();}
  function download(text,name){
    const url=URL.createObjectURL(new Blob([text],{type:"text/csv;charset=utf-8"}));
    const a=document.createElement("a");a.href=url;a.download=name;document.body.appendChild(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  async function run(fromFile){
    if(fromFile?local.disabled:render.disabled)return;
    const selected=fromFile?file.files[0]:null,p=positions();
    clear("Running local ideal numerical reference…");const current=revision;
    busy=true;update();
    try{
      let text;
      if(fromFile){
        if(!selected||!selected.size||selected.size>io.maxBytes)throw Error("Invalid file size.");
        const data=new Uint8Array(await selected.arrayBuffer());
        if(current!==revision)return;
        if(data.some(v=>v>127))throw Error("Require ASCII.");
        text=new TextDecoder().decode(data);
      }else text=io.fixture();
      if(current!==revision)return;
      result=io.run(text,p,48000);
      status.textContent=result.frames+" samples per output; zero algorithmic latency. Peak V: "+
        result.peak.map(v=>v.toExponential(4)).join(" / ")+"; RMS V: "+result.rms.map(v=>v.toExponential(4)).join(" / ")+". Ideal numerical reference only.";
    }catch(e){
      if(current!==revision)return;
      result=null;status.textContent="Local ideal numerical reference refused. No output available.";
    }
    if(current===revision){busy=false;update();}
  }
  for(const b of controls)b.disabled=!ready;
  for(const c of [...controls,file,rate])for(const event of ["input","change"])
    c.addEventListener(event,()=>clear(ready?"Selection changed. Run again to obtain new output.":"Ideal reference unavailable."));
  fixture.addEventListener("click",()=>{if(!fixture.disabled)download(io.fixture(),"ideal-blend-four-input-test.csv");});
  render.addEventListener("click",()=>run(false));
  local.addEventListener("click",()=>run(true));
  output.addEventListener("click",()=>{if(result&&!output.disabled)download(result.csv,"ideal-blend-two-output.csv");});
  clear(ready?"Fixed ideal reference ready. Choose two electrical fractions.":"Ideal reference unavailable. No substitute was selected.");
})();
