// node sim/nearTune.mjs HOME KID [e1,e2,..] [maxDistMm]: for a near body (Sun-orbiting, home planet's SMA) search the offsets (tilt di, dw, dM, dl) that make its relative orbit
// a near-circle round the home planet for each eccentricity, then print the dv from the home planet's low orbit (docs/engine.js porkchop) beside the stock moon's.
import fs from 'fs'; import * as X from '../docs/engine.js';
const L = f => JSON.parse(fs.readFileSync(new URL('../docs/' + f, import.meta.url))), TAU = 2 * Math.PI;
const [home, kid, es = '0.06,0.08,0.10', maxD = '60'] = process.argv.slice(2), raw = L('bodies.json'), st = L('bodies-stock.json').bodies[kid];
const stockDv = (() => { const S = X.makeSystem(L('bodies-stock.json')); return Math.round(X.parentMoon(S[home], S[kid], 0.95 * S[home].soi).dv); })();
const sunGM = raw.bodies.Sun.GM;
function build(p) { const d = JSON.parse(JSON.stringify(raw)), P = d.bodies[home];
  d.bodies.near = { name: 'near', parent: 'Sun', GM: st.GM, radius: st.radius, low: st.radius + (st.low ? st.low - st.radius : 10e3), sma: P.sma, soi: P.sma * (st.GM / sunGM) ** 0.4,
    ecc: p.e, inc: P.inc + p.di, lan: P.lan + p.dl, argpe: P.argpe + p.dw, m0: (P.m0 + p.dM) % TAU };
  return X.makeSystem(d); }
function sep(S) { const A = S[home], G = S.near; let mn = 1e30, mx = 0; for (let i = 0; i < 600; i++) { const t = A.period * i / 600, a = X.state(A, t), g = X.state(G, t), r = Math.hypot(g.r[0] - a.r[0], g.r[1] - a.r[1], g.r[2] - a.r[2]); mn = Math.min(mn, r); mx = Math.max(mx, r); } return [mn, mx]; }
const soiH = raw.bodies[home].soi, need = 1.5 * (soiH + raw.bodies[home].sma * (st.GM / sunGM) ** 0.4);
console.log(kid, 'stock dv', stockDv, ' (home SOI', (soiH / 1e6).toFixed(2), 'Mm, near SOI', (raw.bodies[home].sma * (st.GM / sunGM) ** 0.4 / 1e3).toFixed(1), 'km)');
for (const e of es.split(',').map(Number)) { const J = v => { const [mn, mx] = sep(build({ e, di: v[0], dw: v[1], dM: v[2], dl: v[3] })); return mx / mn + (mn < need ? 10 : 0) + (mx > +maxD * 1e6 ? 10 : 0); };
  let best = null; for (let k = 0; k < 3000; k++) { const v = [Math.random() * 14, Math.random() * 360, (Math.random() * 2 - 1) * 1.5, Math.random() * 360]; const j = J(v); if (!best || j < best.j) best = { j, v }; }
  for (let k = 0; k < 1200; k++) { const v = best.v.map((x, i) => x + (Math.random() - 0.5) * [1, 20, 0.1, 20][i] * (1 - k / 1200)); if (v[0] < 0) continue; const j = J(v); if (j < best.j) best = { j, v }; }
  const S = build({ e, di: best.v[0], dw: best.v[1], dM: best.v[2], dl: best.v[3] }), [mn, mx] = sep(S), A = S[home];
  const pk = X.porkchop(A, S.near, { horizon: 1.02 * A.period, tofMin: 0.03 * A.period, tofMax: 1.5 * A.period });
  console.log(`e ${e} di ${best.v[0].toFixed(2)} dw ${(best.v[1] % 360).toFixed(1)} dM ${best.v[2].toFixed(3)} dl ${(best.v[3] % 360).toFixed(1)} | dist ${(mn / 1e6).toFixed(1)}-${(mx / 1e6).toFixed(1)} Mm | dv ${Math.round(pk.best.dv)} (${(100 * (pk.best.dv / stockDv - 1)).toFixed(0)}% vs stock)`); }
