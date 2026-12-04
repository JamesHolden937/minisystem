// node sim/gapAll.mjs bodies-try.json DUNA_FACTOR: all 21 planet pairs, direct dv minus unpatched direct, smallest first.
import fs from 'fs'; import * as X from '../docs/engine.js';
const L = f => JSON.parse(fs.readFileSync(new URL('../docs/' + f, import.meta.url)));
const d = L(process.argv[2]); const k = +(process.argv[3] || 1); d.bodies.Duna.sma *= k; d.bodies.Duna.soi *= k;
const S = X.makeSystem(d), st = L('legs-stock.json').pl, o = Object.keys(S).filter(n => S[n].parent === 'Sun'), r = [];
for (let i = 0; i < o.length; i++) for (let j = i + 1; j < o.length; j++) { const key = [o[i], o[j]].sort().join('|'), v = X.porkchop(S[o[i]], S[o[j]]).best.dv; r.push([key, Math.round(v - st[key][0][1])]); }
r.sort((a, b) => a[1] - b[1]); console.log(r.slice(0, 5).map(x => x.join(' ')).join(' ; '));
