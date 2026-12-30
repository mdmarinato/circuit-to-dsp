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
