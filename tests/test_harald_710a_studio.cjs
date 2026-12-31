const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const model=require('../web/harald-710a-model.js');
const page=fs.readFileSync('web/harald-710a.html','utf8');
const ui=page.match(/<script>\s*([\s\S]*?)<\/script>/)[1];

test('compiled selectable model validates each position, loads and malformed inputs',()=>{
  for(let a=1;a<=5;a++)for(let b=6;b<=10;b++){
    let x=Array(10).fill(.1); x[a-1]=.125;x[b-1]=-.125;
    const out=model.evaluate([a,b],x);
    assert.equal(out.length,10);
    for(const [k,driver] of [a,b].entries()){
      const sum=model.nominalLoads.slice(5*k,5*k+5).reduce((s,load,j)=>s+(load!==null&&j+1+k*5!==driver?1/load:0),0);
      const expected=x[driver-1]/(1+model.sourceOhms[k]*sum);
      for(const value of out.slice(5*k,5*k+5))assert.ok(Math.abs(value-expected)<1e-7);
    }
  }
  for(const [drivers,inputs] of [
    [[1,2],Array(10).fill(0)],[[1,6],Array(9).fill(0)],
    [[1,6],Array(10)],[[1,6],Array(10).fill(Infinity)],
    [[1,6],Array(10).fill(.151)],[[1,6],Array(10).fill('0.1')],
  ])assert.throws(()=>model.evaluate(drivers,inputs));
});

test('page controller paints all ports and clears any stale result on invalid input',()=>{
  function el(){return {children:[],textContent:'',value:'',valueAsNumber:NaN,
    append(x){this.children.push(x)},replaceChildren(){this.children=[]},
    addEventListener(type,fn){this[type]=fn}}}
  const nodes=Object.fromEntries(['port-results','result-status','driver-a','driver-b','voltage-a',
    'voltage-b','multiple-form'].map(id=>[id,el()]));
  nodes['driver-a'].value='1';nodes['driver-b'].value='6';
  nodes['voltage-a'].valueAsNumber=.125;nodes['voltage-b'].valueAsNumber=-.125;
  vm.runInNewContext(ui,{document:{getElementById:id=>nodes[id],createElement:el},Harald710A:model});
  const rows=()=>nodes['port-results'].children;
  const submit=()=>nodes['multiple-form'].submit({preventDefault(){}});
  assert.equal(rows().length,10);
  assert.equal(rows()[0].children[2].textContent,'Driven (source)');
  assert.equal(rows()[4].children[2].textContent,'Open');
  assert.match(nodes['result-status'].textContent,/no physical validation/);
  nodes['driver-a'].value='5';submit();
  assert.equal(rows()[4].children[2].textContent,'Driven (source)');
  assert.equal(rows()[0].children[2].textContent,'100 kΩ');
  nodes['voltage-a'].valueAsNumber=NaN;submit();
  assert.equal(rows().length,0);
  assert.match(nodes['result-status'].textContent,/finite numeric/);
  nodes['voltage-a'].valueAsNumber=0;submit();
  assert.equal(rows().length,10);
});
