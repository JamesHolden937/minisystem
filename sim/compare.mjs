// node sim/compare.mjs [capIndex]: routed dv of every pair, patched vs unpatched (same routing as docs/app.js), summary.
import fs from 'fs'; import * as X from '../docs/engine.js';
const L = f => JSON.parse(fs.readFileSync(new URL('../docs/' + f, import.meta.url)));
const sets = { p: [X.makeSystem(L('bodies.json')), { ...L('legs.json'), mm: L('moons.json') }], s: [X.makeSystem(L('bodies-stock.json')), { ...L('legs-stock.json'), mm: L('moons-stock.json') }] };
const order = ['Moho','Eve','Kerbin','Duna','Dres','Jool','Eeloo'], cap = +(process.argv[2] || 1);
const names = [...order]; order.forEach(p => Object.keys(sets.p[0]).filter(n => sets.p[0][n].parent === p).forEach(m => { names.push(m); }));
function route(S, legs, s, t) {
  const anc = n => { const r = [n]; while (S[r.at(-1)].parent !== 'Sun') r.push(S[r.at(-1)].parent); return r; };
  const ok = new Set([...anc(s), ...anc(t)]), E = [];
  for (const k in legs.mo) { const [a, b] = k.split('|'); E.push([a, b, legs.mo[k][0]]); }
  for (const k in legs.mm) { const [a, b] = k.split('|'); E.push([a, b, legs.mm[k][0]]); }
  for (const k in legs.pl) { const [a, b] = k.split('|'); let e = legs.pl[k][0]; for (const x of legs.pl[k]) if (x[0] <= cap + 1e-9) e = x; let w = e[1];
    const g = legs.ga[k]; if (g) for (const x in g) w = Math.min(w, g[x][0]); E.push([a, b, w]); }
  const d = {}; ok.forEach(n => d[n] = 1e18); d[s] = 0; const done = {};
  for (let i = 0; i < ok.size; i++) { let u = null; ok.forEach(n => { if (!done[n] && (u === null || d[n] < d[u])) u = n; }); done[u] = 1;
    E.forEach(([a, b, w]) => { if (ok.has(a) && ok.has(b)) { if (a === u && d[u] + w < d[b]) d[b] = d[u] + w; if (b === u && d[u] + w < d[a]) d[a] = d[u] + w; } }); }
  return d[t];
}
const rows = []; for (const a of names) for (const b of names) if (a !== b) rows.push([a, b, route(...sets.p, a, b), route(...sets.s, a, b)]);
fs.writeFileSync(new URL('../docs/compare.json', import.meta.url), JSON.stringify(rows));
const ch = rows.filter(r => r[2] < r[3] - 1), pl = rows.filter(r => !sets.p[0][r[0]].parent.includes('x'));
console.log('routes', rows.length, 'cheaper', ch.length, 'mean diff', Math.round(rows.reduce((s, r) => s + r[2] - r[3], 0) / rows.length));
const P = new Set(order), pp = rows.filter(r => P.has(r[0]) && P.has(r[1]) && r[0] < r[1]);
console.log('planet pairs (patched / stock / diff):'); pp.forEach(r => console.log(r[0].padEnd(7), r[1].padEnd(7), String(Math.round(r[2])).padStart(6), String(Math.round(r[3])).padStart(6), String(Math.round(r[2] - r[3])).padStart(6)));
