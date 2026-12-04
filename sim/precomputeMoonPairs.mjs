// node sim/precomputeMoonPairs.mjs [bodies legs]: recompute only the moon-moon pair legs (same parent) in legs.json; leaves the planet legs and 'ga' alone.
import fs from 'fs'; import * as X from '../docs/engine.js';
const f = new URL('../docs/' + (process.argv[3] || 'legs.json'), import.meta.url), L = JSON.parse(fs.readFileSync(f));
const S = X.makeSystem(JSON.parse(fs.readFileSync(new URL('../docs/' + (process.argv[2] || 'bodies.json'), import.meta.url))));
const CAPS = L.caps, d = s => +(s / X.DAY).toFixed(1);
function pair(A, B, rbMax, lim) {
  const pk = X.porkchop(S[A], S[B]), e = [[1, Math.round(pk.best.dv), d(pk.best.tof), d(pk.best.t0)]]; let prev = null;
  for (const c of CAPS) { if (lim && c > lim * 1.0001 && e.length && e[e.length - 1][0] >= lim * 0.999) break; const cc = lim ? Math.min(c, lim) : c;
    const r = X.biOptimize(S[A], S[B], cc, { rbMax, starts: prev ? [prev] : [] }); prev = r.x;
    const last = e[e.length - 1]; if (r.dv < last[1] - 15) e.push([+cc.toFixed(2), Math.round(r.dv), d(r.tof), 0]); }
  return e;
}
const moons = Object.keys(S).filter(n => S[n].parent !== 'Sun' && S[n].parent), byParent = {};
moons.forEach(m => (byParent[S[m].parent] ||= []).push(m));
for (const P in byParent) { const ms = byParent[P];
  for (let i = 0; i < ms.length; i++) for (let j = i + 1; j < ms.length; j++) { const a = ms[i], b = ms[j];
    const rmax = Math.max(S[a].sma * (1 + S[a].ecc), S[b].sma * (1 + S[b].ecc)), rbMax = 0.95 * S[P].soi, lim = rbMax / rmax, k = L.pl[a + '|' + b] ? a + '|' + b : b + '|' + a;
    L.pl[k] = pair(a, b, rbMax, lim); console.log(k, L.pl[k][0]); } }
fs.writeFileSync(f, JSON.stringify(L)); console.log('done');
