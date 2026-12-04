import fs from 'fs'; import * as X from '../docs/engine.js';
const base = JSON.parse(fs.readFileSync(new URL('../docs/bodies-try.json', import.meta.url))), st = JSON.parse(fs.readFileSync(new URL('../docs/legs-stock.json', import.meta.url))).pl;
for (const k of [1, 0.9, 0.8, 0.7]) { const d = JSON.parse(JSON.stringify(base)); d.bodies.Duna.sma *= k; d.bodies.Duna.soi *= k; const S = X.makeSystem(d), r = [];
  for (const [a, b] of [['Duna', 'Jool'], ['Duna', 'Kerbin'], ['Duna', 'Dres']]) { r.push(a + '|' + b + ' ' + Math.round(X.porkchop(S[a], S[b]).best.dv)); }
  console.log('Duna a x' + k, 'a', (d.bodies.Duna.sma / 1e9).toFixed(2), 'Gm', r.join('; ')); }
