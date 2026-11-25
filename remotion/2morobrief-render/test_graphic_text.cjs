const fs = require('node:fs');
const ts = require('typescript');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const code = ts.transpileModule(fs.readFileSync('src/graphicText.ts', 'utf8'), {
  compilerOptions: {module: ts.ModuleKind.CommonJS},
}).outputText;
const box = {exports: {}};
vm.runInNewContext(code, box);
for (const [number, expected] of [[12.375, '12.375'], [0.025, '0.025'], [200000, '200,000'],
  [-3.125, '-3.125'], [0, '0'], [99.99, '99.99'], [1e-21, '0.000000000000000000001']]) {
  assert.equal(box.exports.formatSourceNumber(number), expected);
}
console.log('Source numbers: decimals, signs, zero and grouping preserved.');
