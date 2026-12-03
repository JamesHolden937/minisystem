// node sim/precomputeMoons.mjs [bodies.json] [out.json]: direct moon exit / intercept costs across systems (no stop in the parent's low orbit).
// For every planet pair a set of heliocentric Lambert candidates is taken from the porkchop grid; the cost of each end is the planet's
// own escape (if the end is the planet) or X.moonExit (if it is a moon).  Writes {"a|b": [dv, flight days]}.
import fs from 'fs'; import * as X from '../docs/engine.js';
const S = X.makeSystem(JSON.parse(fs.readFileSync(new URL('../docs/' + (process.argv[2] || 'bodies.json'), import.meta.url))));
const planets = Object.keys(S).filter(n => S[n].parent === 'Sun'), kids = p => Object.keys(S).filter(n => S[n].parent === p);
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const out = {}; const t0c = Date.now();
for (let i = 0; i < planets.length; i++) for (let j = i + 1; j < planets.length; j++) {
  const A = S[planets[i]], B = S[planets[j]], ea = [A.name, ...kids(A.name)], eb = [B.name, ...kids(B.name)]; if (ea.length + eb.length === 2) continue;
  const Th = X.hohmannTime(A, B), H = 1.05 * Math.max(X.synodic(A, B), A.period, B.period), n0 = Math.min(1500, Math.max(60, Math.ceil(H / (Math.min(A.period, B.period) / 8)))), n1 = 90, t1 = 0.2 * Th, t2 = 3.2 * Th;
  const buckets = new Map();
  for (let a = 0; a < n0; a++) for (let b = 0; b < n1; b++) { const t0 = H * a / n0, tof = t1 + (t2 - t1) * b / (n1 - 1), sa = X.state(A, t0), sb = X.state(B, t0 + tof);
    for (const d of [1, -1]) { const L = X.lambert(sa.r, sb.r, tof, A.mu, d); if (!L) continue; const w1 = sub(L.v1, sa.v), w2 = sub(L.v2, sb.v), c = X.esc(A, Math.hypot(...w1)) + X.esc(B, Math.hypot(...w2));
      const key = d + ':' + (a / 3 | 0) + ':' + (b / 6 | 0), o = buckets.get(key); if (!o || c < o.c) buckets.set(key, { c, w1, w2, tof }); } }
  const cand = [...buckets.values()].sort((x, y) => x.c - y.c).slice(0, 250);
  const cost = (E, w, sg) => E.parent === 'Sun' ? X.esc(E, Math.hypot(...w)) : X.moonExit(S[E.parent], E, w, sg);
  const cA = {}, cB = {}; ea.forEach(n => cA[n] = cand.map(c => cost(S[n], c.w1, 1))); eb.forEach(n => cB[n] = cand.map(c => cost(S[n], c.w2, -1)));
  for (const a of ea) for (const b of eb) { if (a === A.name && b === B.name) continue; let best = null;
    cand.forEach((c, k) => { const v = cA[a][k] + cB[b][k]; if (!best || v < best[0]) best = [v, c.tof]; }); out[a + '|' + b] = [Math.round(best[0]), +(best[1] / X.DAY).toFixed(1)]; }
  console.log(A.name, B.name, Object.keys(out).length, ((Date.now() - t0c) / 1000) | 0, 's');
}
fs.writeFileSync(new URL('../docs/' + (process.argv[3] || 'moons.json'), import.meta.url), JSON.stringify(out)); console.log('done');
