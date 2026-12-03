// node sim/precompute.mjs  ->  docs/legs.json : best dv / flight time of every leg on the true ephemeris, for a range of apoapsis caps.
import fs from 'fs'; import * as X from '../docs/engine.js';
const S = X.makeSystem(JSON.parse(fs.readFileSync(new URL('../docs/' + (process.argv[2] || 'bodies.json'), import.meta.url))));
const names = Object.keys(S).filter(n => n !== 'Sun'), planets = names.filter(n => S[n].parent === 'Sun'), moons = names.filter(n => S[n].parent !== 'Sun');
const CAPS = [1.5, 2, 3, 4, 5, 7, 10, 15, 20, 30, 50, 80, 150], out = { pl: {}, mo: {}, caps: CAPS };
const d = s => +(s / X.DAY).toFixed(1);
function pair(A, B, rbMax, lim) {
  const pk = X.porkchop(S[A], S[B]), e = [[1, Math.round(pk.best.dv), d(pk.best.tof), d(pk.best.t0)]]; let prev = null;
  for (const c of CAPS) { if (lim && c > lim * 1.0001 && e.length && e[e.length - 1][0] >= lim * 0.999) break; const cc = lim ? Math.min(c, lim) : c;
    const r = X.biOptimize(S[A], S[B], cc, { rbMax, starts: prev ? [prev] : [] }); prev = r.x;
    const last = e[e.length - 1]; if (r.dv < last[1] - 15) e.push([+cc.toFixed(2), Math.round(r.dv), d(r.tof), 0]); }
  return e;
}
const t0 = Date.now();
for (let i = 0; i < planets.length; i++) for (let j = i + 1; j < planets.length; j++) { const a = planets[i], b = planets[j]; out.pl[a + '|' + b] = pair(a, b); console.log(a, b, out.pl[a + '|' + b].length, out.pl[a + '|' + b][0], out.pl[a + '|' + b].at(-1), ((Date.now() - t0) / 1000) | 0, 's'); }
const byParent = {}; moons.forEach(m => (byParent[S[m].parent] ||= []).push(m));
for (const P in byParent) { const ms = byParent[P];
  for (const m of ms) { const r = X.parentMoon(S[P], S[m], 0.95 * S[P].soi); out.mo[P + '|' + m] = [Math.round(r.dv), d(r.tof)]; }
  for (let i = 0; i < ms.length; i++) for (let j = i + 1; j < ms.length; j++) { const a = ms[i], b = ms[j], rmax = Math.max(S[a].sma * (1 + S[a].ecc), S[b].sma * (1 + S[b].ecc)), rbMax = 0.95 * S[P].soi, lim = rbMax / rmax;
    out.pl[a + '|' + b] = pair(a, b, rbMax, lim); console.log(a, b, out.pl[a + '|' + b][0], out.pl[a + '|' + b].at(-1), ((Date.now() - t0) / 1000) | 0, 's'); } }
fs.writeFileSync(new URL('../docs/' + (process.argv[3] || 'legs.json'), import.meta.url), JSON.stringify(out));
console.log('done');
