// Execute the real Studio parser/layout/draw seams with the bundled catalogue.
// This is a rendering-contract regression, not a browser or hardware test.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const test=require('node:test');
const vm=require('node:vm');
const html=fs.readFileSync(path.join(__dirname,'../web/circuit-studio.html'),'utf8');
const librarySource=fs.readFileSync(path.join(__dirname,'../web/library.js'),'utf8');
function production(start,end){
  const from=html.indexOf(start),to=html.indexOf(end,from+start.length);
  assert.ok(from>=0 && to>from,'Studio seam moved: '+start);
  return html.slice(from,to);
}
function harness(){
  const elements=new Map();
  const $=id=>{
    if(!elements.has(id))elements.set(id,{innerHTML:'',textContent:'',replaceChildren(){},querySelectorAll(){return [];}});
    return elements.get(id);
  };
  const ctx=vm.createContext({
    $,document:{createElement:()=>({style:{setProperty(){}},append(){}})},
    Option:function(text,value){this.text=text;this.value=value;},
    SI:{g:1e9,meg:1e6,k:1e3,m:1e-3,u:1e-6,n:1e-9,p:1e-12},
    C:[],nodes:null,NI:null,N:0,probe:0,pos:{},x:null,
    isPot:c=>c.n.startsWith('VR')
  });
  vm.runInContext(librarySource+'\n'+[
    production('const fmt=', 'function preparePort()'),
    production('function addPart(', 'function inv(A)'),
    production('function layout()', 'function moveProbe('),
  ].join('\n'),ctx);
  return {ctx,$,run(source){return vm.runInContext(source,ctx);}};
}
test('all bundled AC circuits render the actual declared nodes and grounded op-amp pins',()=>{
  const h=harness();
  const ids=h.run('library.filter(i=>i.ac).map(i=>i.id)');
  assert.ok(ids.includes('bmc067-inverter'));
  for(const id of ids){
    h.ctx.id=id;
    const before=h.run("parse(library.find(i=>i.id===id).netlist); JSON.stringify({C,nodes})");
    h.run('draw()');
    const svg=h.$('#svg').innerHTML;
    assert.doesNotMatch(svg,/undefined|NaN|Infinity/,id);
    assert.equal(h.run('JSON.stringify({C,nodes})'),before,id);
    const parts=JSON.parse(before).C;
    for(const p of parts){
      const group=svg.match(new RegExp('<g class="comp" data-c="'+p.n+'"[^>]*>[\\s\\S]*?</g>'));
      assert.ok(group,id+' '+p.n);
      if(p.k==='O'&&[p.o,p.a,p.b].includes(0))assert.match(group[0],/470/,id+' '+p.n+' must meet the ground rail');
    }
  }
});
test('positive and negative ground pins render without introducing a new node',()=>{
  const h=harness();
  for(const net of ['R1 in sum 10k\nR2 sum out 10k\nO1 out sum 0','R1 in out 10k\nO1 out 0 in']){
    h.ctx.net=net;
    const before=h.run('parse(net);JSON.stringify({C,nodes})');
    h.run('draw()');
    assert.doesNotMatch(h.$('#svg').innerHTML,/NaN|undefined|Infinity/);
    assert.equal(h.run('JSON.stringify({C,nodes})'),before);
  }
});
