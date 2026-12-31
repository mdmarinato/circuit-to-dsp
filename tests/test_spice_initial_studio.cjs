// Execute the production intake seams; this is not a DOM/browser qualification.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const html = fs.readFileSync(path.join(__dirname, '../web/circuit-studio.html'), 'utf8');
function production(start, end) {
  const first = html.indexOf(start);
  const last = html.indexOf(end, first + start.length);
  assert.ok(first >= 0 && last > first, 'Production seam moved: ' + start);
  return html.slice(first, last);
}

const base = 'R1 in out 1k\nC1 out 0 1u';
const forms = ['.ic v(out)=1', '.ic(v(out)=1)', '.ic,v(out)=1', '.IC)v(out)=1', '.ic"v(out)=1'];
const context = vm.createContext({
  kicadXmlType:'application/xml', ltspiceAscType:'application/vnd.ltspice.asc',
  resetCircuit() { assert.fail('Initial-state refusal must precede reset'); },
});
vm.runInContext([
  production('function initialConditionMessage(', 'function loadGraph('),
  production('async function localNetlist(', 'const generatedSynthAudio='),
].join('\n'), context);

test('editor refuses all measured active forms before resetting circuit', () => {
  for (const card of forms) {
    assert.throws(() => context.parse(base + '\r\n  ' + card),
      /initial conditions \(\.ic\) on line 3.*preserve the initial state/);
  }
});
test('offline upload checks the original source before extracting Markdown', async () => {
  const fence = '\x60\x60\x60';
  const block = fence + 'spice\n' + base + '\n' + fence;
  for (const card of forms) {
    for (const [text, type, line] of [
      [base + '\n' + card, 'text/plain', 3],
      ['# Circuit\n' + fence + 'spice\n' + base + '\n' + card + '\n' + fence, 'text/markdown', 5],
      [card + '\n' + block, 'text/markdown', 1],
      [block + '\n' + card, 'text/markdown', 5],
    ]) {
      await assert.rejects(context.localNetlist({text:async () => text}, type),
        new RegExp('initial conditions .* on line ' + line + ' are unsupported'));
    }
  }
});
test('comments and noninitial directives do not trigger this guard', async () => {
  for (const row of ['* .ic(v(out)=1)', '.nodeset(v(out)=1)', '.options reltol=1e-6 ; .ic(v(out)=1)']) {
    const text=base+'\n'+row;
    assert.equal(context.initialConditionMessage(text), '');
    assert.equal(await context.localNetlist({text:async () => text}, 'text/plain'), text);
  }
});

test('editor and raw Markdown refuse conditional records before projection', async () => {
  const fence = '\x60\x60\x60';
  const block = fence + 'spice\n' + base + '\n' + fence;
  for (const [card, name] of [
    ['.if (0)', 'if'], ['.if,(0)', 'if'], ['.if"(0)', 'if'],
    ['.elseif,(1)', 'elseif'], ['.else,', 'else'], ['.endif;', 'endif'],
  ]) {
    const diagnostic = new RegExp('conditional topology \\(\\.' + name + '\\) on line 3');
    assert.throws(() => context.parse(base + '\n' + card), diagnostic);
    await assert.rejects(context.localNetlist({text:async () => base + '\n' + card}, 'text/plain'),
      diagnostic);
    await assert.rejects(context.localNetlist({text:async () => block + '\n' + card}, 'text/markdown'),
      /conditional topology .* on line 5/);
  }
  const comment = base + '\n* .if,(0) is a comment';
  assert.equal(await context.localNetlist({text:async () => comment}, 'text/plain'), comment);
});

test('editor and raw Markdown reject unused subcircuit definitions', async () => {
  const fence = '\x60\x60\x60';
  const block = fence + 'spice\n' + base + '\n' + fence;
  for (const [card, name] of [
    ['.subckt unused in out', 'subckt'], ['.subckt,unused in out', 'subckt'],
    ['.subckt(unused in out)', 'subckt'], ['.subckt"unused in out', 'subckt'],
    ['.ends,unused', 'ends'], ['.ends)', 'ends'],
  ]) {
    const diagnostic = new RegExp('SPICE hierarchy \\(\\.' + name + '\\) on line 3');
    assert.throws(() => context.parse(base + '\n' + card), diagnostic);
    await assert.rejects(context.localNetlist({text:async () => base + '\n' + card}, 'text/plain'),
      diagnostic);
    await assert.rejects(context.localNetlist({text:async () => block + '\n' + card}, 'text/markdown'),
      /SPICE hierarchy .* on line 5/);
  }
  const comment = base + '\n* .subckt,unused in out';
  assert.equal(await context.localNetlist({text:async () => comment}, 'text/plain'), comment);
});

test('editor and raw Markdown reject explicit operating temperature', async () => {
  const fence = '\x60\x60\x60';
  const block = fence + 'spice\n' + base + '\n' + fence;
  for (const card of ['.temp 80', '.temp"80', '.temp"80"', '.TEMP" 80"', '.temp+80']) {
    const diagnostic = /operating temperature \(\.temp\) on line 3/;
    assert.throws(() => context.parse(base + '\n' + card), diagnostic);
    await assert.rejects(context.localNetlist({text:async () => base + '\n' + card}, 'text/plain'),
      diagnostic);
    await assert.rejects(context.localNetlist({text:async () => block + '\n' + card}, 'text/markdown'),
      /operating temperature .* on line 5/);
  }
  const comment = base + '\n* .temp"80';
  assert.equal(await context.localNetlist({text:async () => comment}, 'text/plain'), comment);
});

test('standalone rejects the same circuit-affecting option cards as hosted intake', async () => {
  for (const [row, message, line] of [
    ['.options temp=80', 'temperature option (temp)', 3],
    ['.opt reltol=1e-8\n* comment\n+ tnom=80', 'temperature option (tnom)', 5],
    ['.options rshunt=1k', 'conductance option (rshunt)', 3],
    ['.opt gmin=1e-3', 'conductance option (gmin)', 3],
    ['.options,notcshunt=1u', 'capacitance option (cshunt)', 3],
    ['.opt reltol=1e-6\n+ notcshunt=1u', 'capacitance option (cshunt)', 4],
    ['.optionsrseries=1k', 'series resistance option (rseries)', 3],
    ['.opt rseries', 'series resistance option (rseries)', 3],
  ]) {
    const text = base+'\n'+row;
    const verify = error => error.message.includes(message+' on line '+line);
    assert.throws(() => context.parse(text), verify);
    await assert.rejects(context.localNetlist({text:async () => text}, 'text/plain'), verify);
    const fence='\x60\x60\x60';
    const markdown='# Circuit\n'+fence+'spice\n'+text+'\n'+fence;
    await assert.rejects(context.localNetlist({text:async () => markdown}, 'text/markdown'),
      error => error.message.includes(message+' on line '+(line+2)));
  }
  for (const row of [
      '* .options rseries=1k', '.options reltol=1e-6 ; rseries=1k',
      '.opt reltol=1e-6 // cshunt=1u', '.opt reltol=1e-6 $ temp=80',
      '.opt cshuntsteps=1u', '.options nottemp=80', '.options reltol=1e-6']) {
    const text = base+'\n'+row;
    assert.equal(context.unsupportedSpiceRecordMessage(text), '');
    assert.equal(await context.localNetlist({text:async () => text}, 'text/plain'), text);
  }
});

test('standalone dependency and custom diode records refuse before reset or extraction', async () => {
  const diode = 'R1 in out 10k\nD1 out 0 DSI';
  const fence = '\x60\x60\x60';
  for (const [circuit, card, matcher] of [
    [base, '.inc, "not-loaded.lib"', /model file directive .* on line 3/],
    [base, '.include"not-loaded.lib"', /model file directive .* on line 3/],
    [base, '.lib,not-loaded.lib sec', /model file directive .* on line 3/],
    [diode, '.model, DSI D(IS=1e-5 N=1)', /Custom diode model cards/],
  ]) {
    const text = circuit+'\n'+card;
    assert.throws(() => context.parse(text), err => matcher.test(err.message) && !err.message.includes('not-loaded.lib'));
    await assert.rejects(context.localNetlist({text:async()=>text},'text/plain'),
      err => matcher.test(err.message) && !err.message.includes('not-loaded.lib'));
    await assert.rejects(context.localNetlist({text:async()=>fence+'spice\n'+text+'\n'+fence},'text/markdown'),
      /model file directive|Custom diode model cards/);
  }
  const comment=base+'\n* .include"not-loaded.lib"';
  assert.equal(await context.localNetlist({text:async()=>comment}, 'text/plain'), comment);
});

test('standalone Markdown does not drop additional circuit-shaped records', async () => {
  const fence='\x60\x60\x60';
  const block=fence+'spice\n'+base+'\n'+fence;
  for(const row of ['R2 out 0 1k','R2 a b 2k2','C2 a b 1u','V1 in 0 1',
      '.model, DSI D(IS=1e-5 N=1)','.options, reltol=1e-6','.end;tail','+ x=1']){
    for(const before of [true,false]){
      const input=before?row+'\n'+block:block+'\n'+row;
      await assert.rejects(context.localNetlist({text:async()=>input},'text/markdown'),
        new RegExp('outside the netlist block on line '+(before?1:5)));
    }
  }
  const explicit='.netlist\n'+base+'\n.end';
  await assert.rejects(context.localNetlist({text:async()=>explicit+'\nR2 out 0 1k'}, 'text/markdown'),
    /outside the netlist block on line 5/);
  assert.equal(await context.localNetlist({text:async()=> 'Read the .netlist format.\n'+explicit+'\nA note.'}, 'text/markdown'),explicit);
  const prose='# Circuit notes\nThe .model card is documented.\n* .options, cshunt=1u\n'
    +fence+'python\nprint("not a circuit")\n'+fence+'\n'+block+'\n- A note\n';
  assert.equal((await context.localNetlist({text:async()=>prose}, 'text/markdown')).trim(),base);
});
