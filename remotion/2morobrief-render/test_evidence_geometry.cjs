const fs = require('node:fs');
const ts = require('typescript');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const code = ts.transpileModule(fs.readFileSync('src/evidenceGeometry.ts','utf8'), {compilerOptions:{module:ts.ModuleKind.CommonJS}}).outputText;
const box = {exports:{}}; vm.runInNewContext(code,box);
const {evidenceGeometry, evidenceCamera, markerProgress} = box.exports;
const fixtures = [
  [[220,934,468,52], [[220,935,434,24],[220,961,432,24]]],
  [[70,925,560,70], [[204,951,422,17],[70,974,31,17]]],
  [[40,301,1000,168], [[40,302,966,39],[40,344,617,39]]],
  [[0,0,1080,1920], undefined],
  [[0,0,700,200], [[0,0,680,30],[0,170,400,30]]],
  [[380,1750,700,170], [[380,1890,700,30]]],
  [[100,200,880,900], undefined],
];
let count = 0;
for (const [bbox, marks] of fixtures) for (const cutout of [true,false]) for (const headline of [true,false]) for (const tight of [true,false]) {
  const g = evidenceGeometry(bbox,marks,cutout,headline,tight);
  assert(g.fx>=0 && g.fy>=0 && g.fx+g.fw<=1080 && g.fy+g.fh<=1920);
  assert(g.contentHeight+g.headerHeight <= g.safeHeight);
  for (const move of ['push-in','pull-out','pan-left','pan-right','drift-up','static']) for (const t of [0,.1,.5,.9,1]) {
    const c = evidenceCamera(g,move,t,.08), cx=g.bx+g.bw/2, cy=g.by+g.bh/2;
    const x = v => (cx+(v-cx)*c.zoom-g.fx)*g.fitScale+c.x;
    const y = v => (cy+(v-cy)*c.zoom-g.fy)*g.fitScale+c.y;
    const width=g.fw*g.fitScale, height=g.fh*g.fitScale;
    assert(x(0)<=.001 && x(1080)>=width-.001, 'screenshot coverage x');
    assert(y(0)<=.001 && y(1920)>=height-.001, 'screenshot coverage y');
    for (const m of g.marks) {
      assert(x(m[0])>=-.001 && x(m[0]+m[2])<=width+.001, 'whole line x');
      assert(y(m[1])>=g.fade-.001 && y(m[1]+m[3])<=height-g.fade+.001, 'whole line outside fade');
    }
    if (move==='static') assert.equal(c.zoom,1);
    count++;
  }
}
const g = evidenceGeometry(...fixtures[0],true,false);
assert(g.fitScale>1.8, 'short body passage enlarged from previous 1.65 scale');
assert(g.fh<250, 'unrelated page context reduced');
assert(evidenceCamera(g,'pull-out',0).zoom > evidenceCamera(g,'pull-out',1).zoom);
assert(evidenceCamera(g,'pan-left',0).x > evidenceCamera(g,'pan-left',1).x);
assert(evidenceCamera(g,'pan-right',0).x < evidenceCamera(g,'pan-right',1).x);
for (const duration of [30,60,180,300]) for (const lines of [1,2,10,25]) {
  const deadline = Math.ceil(Math.min(36,(duration-1)*.32));
  assert.equal(markerProgress(deadline,lines-1,lines,duration,30),1);
  assert.equal(markerProgress(0,0,lines,duration,30),0);
}
console.log(`${count} evidence camera bounds, readable crops and marker holds passed.`);
