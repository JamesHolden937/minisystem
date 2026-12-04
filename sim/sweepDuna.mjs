import fs from 'fs'; import * as X from '../docs/engine.js';
const base = JSON.parse(fs.readFileSync(process.argv[2])), st = 4206;
for (const e of [0.05, 0.15, 0.25, 0.32]) { const row = [];
  for (const dw of [0, 90, 180, 270]) { const d = JSON.parse(JSON.stringify(base)); d.bodies.Duna.ecc = e; d.bodies.Duna.argpe = (base.bodies.Duna.argpe + dw) % 360;
    const S = X.makeSystem(d); row.push(Math.round(X.porkchop(S.Duna, S.Jool).best.dv)); }
  console.log('e', e, row.join('  ')); }
