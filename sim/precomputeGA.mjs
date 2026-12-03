// node sim/precomputeGA.mjs  ->  adds docs/legs.json "ga": best single powered gravity assist for every planet pair, per flyby body.
import fs from 'fs'; import * as X from '../docs/engine.js';
const S = X.makeSystem(JSON.parse(fs.readFileSync(new URL('../docs/' + (process.argv[2] || 'bodies.json'), import.meta.url)))), f = new URL('../docs/' + (process.argv[3] || 'legs.json'), import.meta.url), L = JSON.parse(fs.readFileSync(f));
const P = Object.keys(S).filter(n => S[n].parent === 'Sun'); L.ga = {};
for (let i = 0; i < P.length; i++) for (let j = i + 1; j < P.length; j++) { const a = P[i], b = P[j], e = {};
  for (const x of P) { if (x === a || x === b) continue; const r = X.gaSearch(S[a], S[b], S[x], { m: 36 }); if (r) e[x] = [Math.round(r.dv), +(r.tof / X.DAY).toFixed(1)]; }
  L.ga[a + '|' + b] = e; console.log(a, b, JSON.stringify(e)); }
fs.writeFileSync(f, JSON.stringify(L)); console.log('done');
