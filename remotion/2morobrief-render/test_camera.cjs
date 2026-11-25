const fs = require('node:fs');
const ts = require('typescript');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const code = ts.transpileModule(fs.readFileSync('src/cameraBounds.ts','utf8'), {compilerOptions:{module:ts.ModuleKind.CommonJS}}).outputText;
const box = {exports:{}}; vm.runInNewContext(code,box);
let count = 0;
for (const bbox of [[260,500,440,400],[100,200,880,900],[0,0,1080,1920],[20,1450,700,100]]) {
  for(let scale=1;scale<=3;scale+=.025) {
    const c=box.exports.boundedCamera(scale,-200,-400,bbox);
    if(!c.feasible) continue;
    assert(c.x<=.001 && c.x+1080*scale>=1079.999);
    assert(c.y<=.001 && c.y+1920*scale>=1919.999);
    assert(c.x+bbox[0]*scale>=63.999 && c.x+(bbox[0]+bbox[2])*scale<=916.001);
    assert(c.y+bbox[1]*scale>=179.999 && c.y+(bbox[1]+bbox[3])*scale<=1250.001);
    count++;
  }
}
assert(count>10); console.log(`Camera coverage and protected evidence: ${count} feasible transforms passed.`);
