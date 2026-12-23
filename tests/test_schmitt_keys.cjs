const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {runInNewContext}=require('node:vm');
const source=readFileSync(require.resolve('../web/schmitt-keys.js'),'utf8');

function bench(){
  let now=0, count=0, starts=0;
  const contexts=[], timers=new Map();
  class Element extends EventTarget {
    constructor(){super();this.children=[];this.attrs={};this.textContent='';}
    setAttribute(k,v){this.attrs[k]=v;}
    focus(){}
    append(el){this.children.push(el);}
    emit(type,props={}){this.dispatchEvent(Object.assign(new Event(type),props));}
  }
  const keyboard=new Element(), status=new Element(), oct=new Element(), stop=new Element();
  const window=new Element(), document=new Element();
  const panel=new Element();
  oct.value='4';
  panel.querySelector=name=>({'[data-keys]':keyboard,'[data-keys-status]':status,
    select:oct,'[data-keys-stop]':stop})[name];
  document.createElement=()=>new Element();
  class AudioContext {
    constructor(){this.state='suspended';this.currentTime=0;this.sampleRate=48000;this.resumes=[];contexts.push(this);}
    resume(){return new Promise((resolve,reject)=>this.resumes.push({
      resolve:()=>{if(this.state!=='closed')this.state='running';resolve();},reject
    }));}
    close(){this.state='closed';return Promise.resolve();}
    createPeriodicWave(){}
    createGain(){
      return {gain:{setValueAtTime(){},linearRampToValueAtTime(){},cancelScheduledValues(){}},
        connect(){},disconnect(){}};
    }
    createOscillator(){
      return {setPeriodicWave(){},frequency:{},connect(to){return to;},start(){starts++;},stop(){},disconnect(){}};
    }
  }
  const sandbox={window,document,AudioContext,
    setTimeout(fn,ms){timers.set(++count,{at:now+ms,fn});return count;},
    clearTimeout(id){timers.delete(id);}};
  runInNewContext(source,sandbox);
  const mounted=sandbox.schmittKeys.mount(panel,()=>{});
  mounted.set([.1,0]);
  const settle=async()=>{for(let i=0;i<5;i++)await Promise.resolve();};
  return {contexts,status,mounted,settle,
    down(code='KeyA'){keyboard.emit('keydown',{code});},
    up(code='KeyA'){window.emit('keyup',{code});},
    tap(i=0){keyboard.children[i].emit('click');},
    stop(){keyboard.emit('keydown',{code:'Escape',key:'Escape'});},
    pressed:()=>keyboard.children.filter(el=>el.attrs['aria-pressed']==='true').map(el=>el.textContent),
    starts:()=>starts,
    async tick(ms){
      const end=now+ms;
      while(true){
        const next=[...timers].filter(([,t])=>t.at<=end).sort((a,b)=>a[1].at-b[1].at)[0];
        if(!next)break;
        timers.delete(next[0]);now=next[1].at;next[1].fn();await settle();
      }
      now=end;await settle();
    }
  };
}

test('unavailable audio reports progress, times out and permits a clean retry',async()=>{
  const b=bench();
  b.down();
  assert.match(b.status.textContent,/Starting/);
  await b.tick(2999);
  assert.deepEqual(b.pressed(),[]);
  assert.match(b.status.textContent,/Starting/);
  await b.tick(1);
  assert.match(b.status.textContent,/Try again/);
  assert.equal(b.contexts[0].state,'closed');
  b.contexts[0].resumes[0].resolve();
  await b.settle();
  assert.equal(b.starts(),0);
  b.up();b.down('KeyS');
  b.contexts[1].resumes[0].resolve();
  await b.settle();
  assert.deepEqual(b.pressed(),['S']);
});

test('release and Escape cancel an unfinished start without a late note or error',async()=>{
  const b=bench();
  b.down();
  b.up();
  assert.equal(b.status.textContent,'');
  b.contexts[0].resumes[0].resolve();
  await b.tick(3500);
  assert.equal(b.starts(),0);
  b.down();b.stop();
  b.contexts[0].resumes[1].reject(Error('late rejection'));
  await b.tick(3500);
  assert.equal(b.status.textContent,'');
  assert.equal(b.starts(),0);
});

test('a screen tap waits for sound, then releases at its normal duration',async()=>{
  const b=bench();
  b.tap(2);
  await b.tick(1100);
  assert.match(b.status.textContent,/Starting/);
  b.contexts[0].resumes[0].resolve();
  await b.settle();
  assert.deepEqual(b.pressed(),['S']);
  await b.tick(260);
  assert.deepEqual(b.pressed(),[]);
  assert.equal(b.status.textContent,'');
  assert.equal(b.starts(),1);
});

test('a fresh request wins over a stale tap and a replaced circuit cancels startup',async()=>{
  const b=bench();
  b.tap();
  b.down('KeyS');
  b.contexts[0].resumes[0].resolve();
  b.contexts[0].resumes[1].resolve();
  await b.settle();
  assert.deepEqual(b.pressed(),['S']);
  b.up('KeyS');
  assert.deepEqual(b.pressed(),[]);
  b.down();
  b.mounted.set([.2,0]);
  b.contexts[0].resumes[2].resolve();
  await b.tick(3500);
  assert.equal(b.status.textContent,'');
  assert.equal(b.starts(),1);
});
