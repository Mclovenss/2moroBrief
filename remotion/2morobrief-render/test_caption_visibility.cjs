const fs = require('node:fs');
const ts = require('typescript');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const code = ts.transpileModule(fs.readFileSync('src/captionVisibility.ts', 'utf8'), {
  compilerOptions: {module: ts.ModuleKind.CommonJS},
}).outputText;
const sandbox = {exports: {}};
vm.runInNewContext(code, sandbox);
const {cueForFrame} = sandbox.exports;
const first = {startFrame: 10, endFrame: 20, words: [{startFrame: 10, endFrame: 20}]};
const second = {startFrame: 24, endFrame: 40};
const third = {startFrame: 60, endFrame: 80};
const cues = [first, second, third];
const before = JSON.stringify(cues);
assert.equal(cueForFrame(cues, 9, 30), undefined);
assert.equal(cueForFrame(cues, 10, 30), first);
assert.equal(cueForFrame(cues, 20, 30), first);
assert.equal(cueForFrame(cues, 23, 30), first);
assert.equal(cueForFrame(cues, 24, 30), second);
assert.equal(cueForFrame(cues, 40, 30), undefined);
assert.equal(cueForFrame(cues, 59, 30), undefined);
assert.equal(cueForFrame(cues, 60, 30), third);
assert.equal(cueForFrame(cues, 80, 30), undefined);
assert.equal(cueForFrame([], 10, 30), undefined);
assert.equal(JSON.stringify(cues), before, 'Acoustic cue and word times must remain untouched');
console.log('Caption visibility: short gaps held, real pauses cleared, word timing unchanged.');
