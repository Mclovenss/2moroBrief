const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const ts = require('typescript');
const code = ts.transpileModule(fs.readFileSync('src/cutoutMotion.ts', 'utf8'), {
  compilerOptions: {module: ts.ModuleKind.CommonJS},
}).outputText;
const box = {exports: {}};
vm.runInNewContext(code, box);
let checked = 0;
for (const fps of [24, 30, 60]) for (const seconds of [2, 3, 6]) for (const direction of [-1, 1]) {
  const end = seconds * fps;
  for (let f = -1; f <= end; f++) {
    const m = box.exports.cutoutMotion(f, end, fps, direction);
    assert.equal(m.visible, f >= 0 && f < end);
    assert.ok(m.opacity >= 0 && m.opacity <= 1);
    assert.ok(m.scale >= .92 && m.scale <= 1);
    assert.ok(Math.abs(m.rotate) <= 2 && Math.abs(m.x) <= 6);
    if (f >= .4 * fps && f <= end - 8) {
      assert.equal(m.opacity, 1); assert.equal(m.scale, 1);
      assert.equal(Math.abs(m.x), 0); assert.equal(m.y, 0); assert.equal(Math.abs(m.rotate), 0);
    }
    // The full paper contour plus thickness fits both original pair and wider
    // solo bands throughout the entrance/hold/exit, before the outer clip.
    for (const width of [368, 448]) for (const x of [23, width - 22]) for (const y of [20, 375]) {
      const radians = m.rotate * Math.PI / 180;
      const px = (x - width / 2) * m.scale, py = (y - 240) * m.scale;
      const tx = width / 2 + px * Math.cos(radians) - py * Math.sin(radians) + m.x;
      const ty = 240 + px * Math.sin(radians) + py * Math.cos(radians) + m.y;
      assert.ok(tx >= 0 && tx <= width && ty >= 0 && ty <= 400);
    }
    checked++;
  }
}
console.log(`${checked} cutout motion samples passed: bounded contour, steady hold, clean exit.`);
