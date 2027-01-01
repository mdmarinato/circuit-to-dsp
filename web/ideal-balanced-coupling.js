/* Local numerical reference UI. Each selection invalidates earlier asynchronous reads. */
(function(){
  "use strict";
  const runtime=globalThis.idealBalancedCouplingRuntime,io=globalThis.idealBalancedCouplingCsv;
  const byId=id=>document.getElementById(id);
  const load=byId("balanced-load"),file=byId("balanced-file"),rate=byId("balanced-rate");
  const fixture=byId("balanced-test-csv"),render=byId("balanced-render"),local=byId("balanced-file-render"),
    output=byId("balanced-output-csv"),status=byId("balanced-output");
  const expected=[600,2000,10000,100000];
  const ready=runtime?.rateHz===48000&&JSON.stringify(runtime?.loadsOhm)===JSON.stringify(expected)&&
    typeof io?.run==="function"&&typeof io?.fixture==="function";
  let revision=0,result=null,busy=false;
  const chosen=()=>expected.find(n=>String(n)===load.value);
  function update(){
    const permitted=ready&&chosen()!==undefined&&!busy;
    fixture.disabled=!ready||busy;render.disabled=!permitted;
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
    const selected=fromFile?file.files[0]:null,loadOhm=chosen();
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
      result=io.run(text,loadOhm,48000);
      status.textContent=result.frames+" samples per output; load "+result.loadOhm+" Ω. Peak V: "+
        result.peak.map(v=>v.toExponential(4)).join(" / ")+"; RMS V: "+result.rms.map(v=>v.toExponential(4)).join(" / ")+
        ". Ideal numerical reference only; not hardware fidelity.";
    }catch(e){
      if(current!==revision)return;
      result=null;status.textContent="Local ideal numerical reference refused. No output available.";
    }
    if(current===revision){busy=false;update();}
  }
  load.disabled=!ready;
  for(const c of [load,file,rate])for(const event of ["input","change"])
    c.addEventListener(event,()=>clear(ready?"Selection changed. Run again to obtain new output.":"Ideal reference unavailable."));
  fixture.addEventListener("click",()=>{if(!fixture.disabled)download(io.fixture(),"ideal-balanced-one-input-test.csv");});
  render.addEventListener("click",()=>run(false));local.addEventListener("click",()=>run(true));
  output.addEventListener("click",()=>{if(result&&!output.disabled)download(result.csv,"ideal-balanced-differential-output.csv");});
  clear(ready?"Fixed ideal reference ready. Choose a hypothetical load.":"Ideal reference unavailable. No substitute was selected.");
})();
