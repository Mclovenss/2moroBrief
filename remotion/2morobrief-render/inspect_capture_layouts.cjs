// Reuse the renderer's geometry so mobile checks cannot drift from the edit.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const ts = require('typescript');
const source = fs.readFileSync(path.join(__dirname, 'src/evidenceGeometry.ts'), 'utf8');
const code = ts.transpileModule(source, {compilerOptions: {module: ts.ModuleKind.CommonJS}}).outputText;
const moduleBox = {exports: {}};
vm.runInNewContext(code, moduleBox);
const input = JSON.parse(fs.readFileSync(0, 'utf8'));
const result = input.map(item => {
  const g = moduleBox.exports.evidenceGeometry(item.bbox, item.highlights,
    item.hasCutout, Boolean(item.headline), Boolean(item.tightCrop), 32,
    item.canvasWidth || 1080, item.canvasHeight || 1920);
  const lineSizes = (item.highlights || []).map(line => line[3] * g.fitScale / 3);
  const minimum = lineSizes.length ? Math.min(...lineSizes) : null;
  const readingSeconds = item.duration ? Math.max(.1, item.duration - Math.min(1.2, item.duration * .32)) : null;
  const warnings = [];
  if (minimum !== null && minimum < 12) warnings.push(`Proving line boxes reach only ${minimum.toFixed(1)}px at 360px phone width. Inspect or choose a more readable source passage.`);
  if (readingSeconds && item.words > readingSeconds * 3) warnings.push(`${item.words} target words with about ${readingSeconds.toFixed(1)}s after the marker. Review the reading hold.`);
  if (!lineSizes.length) warnings.push('Chart/table capture: inspect axis labels, units and legend manually at phone size.');
  return {...item, minimum_line_box_phone_px: minimum, reading_seconds: readingSeconds,
    geometry: g, warnings};
});
process.stdout.write(JSON.stringify(result));
