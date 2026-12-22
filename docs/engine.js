// minisystem transfer engine: Kepler ephemeris, universal-variable Lambert, patched-conic leg costs.  SI units, seconds.
// Runs in the browser and in Node (sim/precompute.mjs).  Low orbits are free circular orbits (any plane, any direction).
const TAU = 2 * Math.PI, R2 = Math.PI / 180;
export const DAY = 21300.24;                       // display unit of every "day" in docs/*.json: the unscaled Kerbin day. The x2.5 Kerbin's own solar day is 32324 s

export function makeSystem(data) {
  const b = data.bodies;
  for (const n in b) { const o = b[n]; if (o.parent) { o.mu = b[o.parent].GM; o.n = Math.sqrt(o.mu / o.sma ** 3); o.period = TAU / o.n;
    const w = o.argpe * R2, i = o.inc * R2, L = o.lan * R2, cw = Math.cos(w), sw = Math.sin(w), ci = Math.cos(i), si = Math.sin(i), cL = Math.cos(L), sL = Math.sin(L);
    o.P = [cL * cw - sL * sw * ci, sL * cw + cL * sw * ci, sw * si];        // perifocal x axis in the parent frame
    o.Q = [-cL * sw - sL * cw * ci, -sL * sw + cL * cw * ci, cw * si];      // perifocal y axis
    o.spin = Math.cos(i) >= 0 ? 1 : -1; } }
  return b;
}
function kepler(M, e) { M = ((M % TAU) + TAU) % TAU; let E = e < 0.8 ? M : Math.PI; for (let k = 0; k < 50; k++) { const d = (E - e * Math.sin(E) - M) / (1 - e * Math.cos(E)); E -= d; if (Math.abs(d) < 1e-13) break; } return E; }
// state in the parent frame at mean anomaly M
export function stateM(o, M) {
  const E = kepler(M, o.ecc), cE = Math.cos(E), sE = Math.sin(E), a = o.sma, e = o.ecc, s = Math.sqrt(1 - e * e), rr = 1 - e * cE;
  const x = a * (cE - e), y = a * s * sE, vx = -a * o.n * sE / rr, vy = a * o.n * s * cE / rr;
  return { r: [x * o.P[0] + y * o.Q[0], x * o.P[1] + y * o.Q[1], x * o.P[2] + y * o.Q[2]], v: [vx * o.P[0] + vy * o.Q[0], vx * o.P[1] + vy * o.Q[1], vx * o.P[2] + vy * o.Q[2]] };
}
export const state = (o, t) => stateM(o, o.m0 + o.n * t);
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], norm = a => Math.hypot(a[0], a[1], a[2]);
function stump(z) { if (z > 1e-8) { const s = Math.sqrt(z); return [(1 - Math.cos(s)) / z, (s - Math.sin(s)) / (s * s * s)]; } if (z < -1e-8) { const s = Math.sqrt(-z); return [(Math.cosh(s) - 1) / -z, (Math.sinh(s) - s) / (s * s * s)]; } return [0.5, 1 / 6]; }
// zero-revolution Lambert; dir = +1 prograde about +z, -1 retrograde.  Returns {v1, v2} or null
export function lambert(r1, r2, dt, mu, dir) {
  const n1 = norm(r1), n2 = norm(r2); let c = dot(r1, r2) / (n1 * n2); c = Math.max(-1, Math.min(1, c));
  const cz = cross(r1, r2)[2]; let th = Math.acos(c); if (dir > 0 ? cz < 0 : cz >= 0) th = TAU - th;
  if (Math.abs(Math.sin(th)) < 1e-9) th += 1e-7;
  const A = Math.sin(th) * Math.sqrt(n1 * n2 / (1 - Math.cos(th))), sm = Math.sqrt(mu);
  const F = z => { const [C, S] = stump(z), y = n1 + n2 + A * (z * S - 1) / Math.sqrt(C); if (y < 0) return [NaN, y]; return [Math.pow(y / C, 1.5) * S + A * Math.sqrt(y) - sm * dt, y]; };
  let lo = -4e3, hi = TAU * TAU - 1e-6;
  for (let k = 0; k < 100; k++) { const z = (lo + hi) / 2, [f] = F(z); if (isNaN(f)) { if (A > 0) lo = z; else hi = z; } else if (f > 0) hi = z; else lo = z; }
  const z = (lo + hi) / 2, [f, y] = F(z); if (isNaN(f) || Math.abs(f) > 1e-3 * sm * dt + 1e-3) return null;
  const fg = 1 - y / n1, g = A * Math.sqrt(y / mu), gd = 1 - y / n2;
  return { v1: [0, 1, 2].map(i => (r2[i] - fg * r1[i]) / g), v2: [0, 1, 2].map(i => (gd * r2[i] - r1[i]) / g) };
}
// cost of leaving / entering a low circular orbit of body o (free plane) with hyperbolic excess vinf, measured to the SOI edge
export const vhyp = (o, vinf) => Math.sqrt(vinf * vinf + 2 * o.GM * (1 / o.low - 1 / o.soi));
export const esc = (o, vinf) => vhyp(o, vinf) - Math.sqrt(o.GM / o.low);
const vell = (mu, r, other) => Math.sqrt(2 * mu * other / (r * (r + other)));

function nelder(f, x0, step, iters) {
  const n = x0.length; let P = [x0.slice()]; for (let i = 0; i < n; i++) { const p = x0.slice(); p[i] += step[i]; P.push(p); }
  let V = P.map(f);
  for (let k = 0; k < iters; k++) {
    const idx = V.map((v, i) => i).sort((a, b) => V[a] - V[b]); P = idx.map(i => P[i]); V = idx.map(i => V[i]);
    const c = Array(n).fill(0); for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) c[j] += P[i][j] / n;
    const at = (t) => c.map((v, j) => v + t * (P[n][j] - v)), xr = at(-1), fr = f(xr);
    if (fr < V[0]) { const xe = at(-2), fe = f(xe); if (fe < fr) { P[n] = xe; V[n] = fe; } else { P[n] = xr; V[n] = fr; } }
    else if (fr < V[n - 1]) { P[n] = xr; V[n] = fr; }
    else { const xc = fr < V[n] ? at(-0.5) : at(0.5), fc = f(xc); if (fc < Math.min(fr, V[n])) { P[n] = xc; V[n] = fc; } else for (let i = 1; i <= n; i++) { P[i] = P[0].map((v, j) => v + 0.5 * (P[i][j] - v)); V[i] = f(P[i]); } }
  }
  let b = 0; for (let i = 1; i <= n; i++) if (V[i] < V[b]) b = i; return [P[b], V[b]];
}
export { nelder };

// ---- direct two-body legs on the true ephemeris (porkchop) -------------------------------------------------------------
// Departure from low orbit of A at time t0, arrival at low orbit of B at t0+tof, both in the common parent's frame.
export function directCost(A, B, t0, tof) {
  const sa = state(A, t0), sb = state(B, t0 + tof); let best = null;
  for (const d of [1, -1]) { const L = lambert(sa.r, sb.r, tof, A.mu, d); if (!L) continue;
    const c = esc(A, norm(sub(L.v1, sa.v))) + esc(B, norm(sub(L.v2, sb.v))); if (!best || c < best.dv) best = { dv: c, dir: d, vinf1: norm(sub(L.v1, sa.v)), vinf2: norm(sub(L.v2, sb.v)) }; }
  return best;
}
export function synodic(A, B) { const w = Math.abs(A.spin * A.n - B.spin * B.n); return TAU / w; }
export function hohmannTime(A, B) { return Math.PI * Math.sqrt(((A.sma + B.sma) / 2) ** 3 / A.mu); }
// scan departure time over `horizon` (default 1.05 synodic periods) and flight time; returns the grid and the refined best
export function porkchop(A, B, opt = {}) {
  const Th = hohmannTime(A, B), H = opt.horizon ?? 1.05 * Math.max(synodic(A, B), A.period, B.period);
  const n0 = opt.n0 ?? Math.min(1500, Math.max(60, Math.ceil(H / (Math.min(A.period, B.period) / 8)))), n1 = opt.n1 ?? 90;
  const t1 = opt.tofMin ?? 0.2 * Th, t2 = opt.tofMax ?? 3.2 * Th, grid = [], cells = [];
  for (let i = 0; i < n0; i++) { const row = []; for (let j = 0; j < n1; j++) { const t0 = H * i / n0, tof = t1 + (t2 - t1) * j / (n1 - 1), r = directCost(A, B, t0, tof); row.push(r ? r.dv : NaN); if (r) cells.push([r.dv, t0, tof]); } grid.push(row); }
  cells.sort((a, b) => a[0] - b[0]); let best = null;
  for (const [, t0, tof] of cells.slice(0, 12)) { const [x, v] = nelder(p => { const r = p[1] > 0 ? directCost(A, B, p[0], p[1]) : null; return r ? r.dv : 1e12; }, [t0, tof], [H / n0, (t2 - t1) / n1], 80);
    if (v < 1e11 && (!best || v < best.dv)) best = { dv: v, t0: x[0], tof: x[1] }; }
  return { grid, n0, n1, H, t1, t2, best };
}

// ---- bi-elliptic with a deep-space manoeuvre; phasing relaxed (wait at either end, tune the last leg by < one period) --------
// x = [MA, MB, ln(rb/rmax), lon, lat, f1, f2]; MA, MB mean anomalies at departure and arrival, f1, f2 scale each leg's time.
export function biCost(A, B, x, capRatio, rbMax) {
  const rmax = Math.max(A.sma * (1 + A.ecc), B.sma * (1 + B.ecc)); let lr = x[2]; const rb = Math.min(rmax * Math.exp(lr), rbMax ?? 1e30, rmax * capRatio);
  if (rb < 1.001 * rmax * 0 || rb <= 0) return 1e12;
  const sa = stateM(A, x[0]), sb = stateM(B, x[1]), cl = Math.cos(x[4]), W = [rb * cl * Math.cos(x[3]), rb * cl * Math.sin(x[3]), rb * Math.sin(x[4])];
  const T1 = Math.exp(x[5]) * Math.PI * Math.sqrt(((norm(sa.r) + rb) / 2) ** 3 / A.mu), T2 = Math.exp(x[6]) * Math.PI * Math.sqrt(((norm(sb.r) + rb) / 2) ** 3 / A.mu);
  let best = 1e12;
  for (const d1 of [1, -1]) { const L1 = lambert(sa.r, W, T1, A.mu, d1); if (!L1) continue;
    for (const d2 of [1, -1]) { const L2 = lambert(W, sb.r, T2, A.mu, d2); if (!L2) continue;
      const c = esc(A, norm(sub(L1.v1, sa.v))) + norm(sub(L2.v1, L1.v2)) + esc(B, norm(sub(L2.v2, sb.v))); if (c < best) best = c; } }
  return best;
}
export function biDetail(A, B, x, capRatio, rbMax) {
  const rmax = Math.max(A.sma * (1 + A.ecc), B.sma * (1 + B.ecc)), rb = Math.min(rmax * Math.exp(x[2]), rbMax ?? 1e30, rmax * capRatio);
  const T1 = Math.exp(x[5]) * Math.PI * Math.sqrt(((norm(stateM(A, x[0]).r) + rb) / 2) ** 3 / A.mu), T2 = Math.exp(x[6]) * Math.PI * Math.sqrt(((norm(stateM(B, x[1]).r) + rb) / 2) ** 3 / A.mu);
  return { rb, ratio: rb / rmax, T1, T2, tof: T1 + T2 };
}
let seed = 12345; const rnd = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
export function biOptimize(A, B, capRatio, opt = {}) {
  const rbMax = opt.rbMax, lnCap = Math.log(capRatio), samples = opt.samples ?? 4000, keep = opt.keep ?? 8, starts = opt.starts ?? [];
  const f = x => { const y = x.slice(); y[2] = Math.min(Math.max(y[2], Math.log(0.4)), lnCap); y[5] = Math.min(Math.max(y[5], -1.5), 1.5); y[6] = Math.min(Math.max(y[6], -1.5), 1.5); return biCost(A, B, y, capRatio, rbMax); };
  const pool = starts.map(s => [f(s), s]);
  for (let i = 0; i < samples; i++) { const x = [rnd() * TAU, rnd() * TAU, Math.log(0.6) + rnd() * (lnCap - Math.log(0.6)), rnd() * TAU, (rnd() - 0.5) * Math.PI * 0.8, (rnd() - 0.5) * 1.6, (rnd() - 0.5) * 1.6]; pool.push([f(x), x]); }
  pool.sort((a, b) => a[0] - b[0]); let best = null;
  for (const [, x] of pool.slice(0, keep)) { let p = x, v;
    for (let r = 0; r < 4; r++) [p, v] = nelder(f, p, [0.3, 0.3, 0.3, 0.3, 0.2, 0.2, 0.2].map(s => s / (1 + r)), 250);
    if (!best || v < best.dv) best = { dv: v, x: p }; }
  best.x[2] = Math.min(Math.max(best.x[2], Math.log(0.4)), lnCap); best.x[5] = Math.min(Math.max(best.x[5], -1.5), 1.5); best.x[6] = Math.min(Math.max(best.x[6], -1.5), 1.5);
  return { ...best, ...biDetail(A, B, best.x, capRatio, rbMax) };
}

// ---- parent low orbit <-> moon (the parking orbit's plane is free, so the moon's tilt and direction cost nothing) ------------
// Ellipse from a tangent burn at the parent's low orbit (apoapsis ra) crossing the moon's radius; the moon is met at any point of
// its (inclined, eccentric) orbit; the arrival velocity may point anywhere around the radius vector.  Scans moon phase and ra.
export function parentMoon(P, Mo, raMax) {
  const mu = P.GM, rl = P.low, vc = Math.sqrt(mu / rl); let best = null;
  for (let k = 0; k < 360; k++) { const s = stateM(Mo, k * TAU / 360), r = norm(s.r), vr = dot(s.v, s.r) / r, vp = Math.sqrt(Math.max(dot(s.v, s.v) - vr * vr, 0));
    for (let j = 0; j < 160; j++) { const ra = r * Math.pow(raMax / r, j / 159); if (ra < r) continue;
      const a = (rl + ra) / 2, e = (ra - rl) / (ra + rl), h = Math.sqrt(mu * a * (1 - e * e)), vpt = h / r, ener = 2 * mu / r - mu / a, vrt = Math.sqrt(Math.max(ener - vpt * vpt, 0));
      const dv1 = vell(mu, rl, ra) - vc;
      for (const sg of [1, -1]) { const vinf = Math.hypot(sg * vrt - vr, vpt - vp), tot = dv1 + esc(Mo, vinf);
        if (!best || tot < best.dv) { const cosE = (1 - r / a) / e, E = Math.acos(Math.max(-1, Math.min(1, cosE))), Ee = sg > 0 ? E : TAU - E, tf = Math.sqrt(a ** 3 / mu) * (Ee - e * Math.sin(Ee)); best = { dv: tot, tof: tf, ra, phase: k, vinf }; } } } }
  return best;
}

// ---- gravity assist: A -> flyby of X -> B, powered flyby at periapsis -------------------------------------------------------
// vi, vo: excess velocity vectors relative to X before and after.  The turn is made by one hyperbola in, one out, sharing a periapsis rp >= X.low.
// Cost: the periapsis burn that evens the two speeds; if even the minimum periapsis cannot turn enough, the rest is paid as a vector burn at the SOI edge.
export function flyby(X, vi, vo) {
  const a = norm(vi), b = norm(vo), mu = X.GM; let c = dot(vi, vo) / (a * b); c = Math.max(-1, Math.min(1, c)); const al = Math.acos(c);
  const turn = rp => Math.asin(1 / (1 + rp * a * a / mu)) + Math.asin(1 / (1 + rp * b * b / mu)), burn = rp => Math.abs(Math.sqrt(b * b + 2 * mu / rp) - Math.sqrt(a * a + 2 * mu / rp));
  if (turn(X.low) < al) { const be = al - turn(X.low); return { dv: burn(X.low) + Math.sqrt(a * a + b * b - 2 * a * b * Math.cos(be)), rp: X.low, short: be }; }
  let lo = X.low, hi = X.soi; if (turn(hi) > al) return { dv: burn(hi), rp: hi, short: 0 };
  for (let k = 0; k < 50; k++) { const m = (lo + hi) / 2; if (turn(m) > al) lo = m; else hi = m; }
  const rp = (lo + hi) / 2; return { dv: burn(rp), rp, short: 0 };
}
function gaCost(A, B, X, t1, tof1, tof2) {
  const mu = A.mu, sx = state(X, t1), sa = state(A, t1 - tof1), sb = state(B, t1 + tof2); let best = 1e12;
  for (const d1 of [1, -1]) { const L1 = lambert(sa.r, sx.r, tof1, mu, d1); if (!L1) continue; const c1 = esc(A, norm(sub(L1.v1, sa.v))), vi = sub(L1.v2, sx.v);
    for (const d2 of [1, -1]) { const L2 = lambert(sx.r, sb.r, tof2, mu, d2); if (!L2) continue; const c = c1 + flyby(X, vi, sub(L2.v1, sx.v)).dv + esc(B, norm(sub(L2.v2, sb.v))); if (c < best) best = c; } }
  return best;
}
export function gaSearch(A, B, X, opt = {}) {
  const mu = A.mu, H = 1.05 * Math.max(A.period, B.period, X.period), m = opt.m ?? 30, n1 = Math.min(1500, Math.max(80, Math.ceil(H / (Math.min(A.period, B.period, X.period) / 8))));
  const th = (P, Q) => hohmannTime(P, Q), tA = th(A, X), tB = th(X, B), fr = (T, k) => T * (0.2 + 3.3 * k / (m - 1)); const cands = [];
  for (let i = 0; i < n1; i++) { const t1 = H * i / n1, sx = state(X, t1), ins = [], outs = [];
    for (let k = 0; k < m; k++) { const tof = fr(tA, k), sa = state(A, t1 - tof);
      for (const d of [1, -1]) { const L = lambert(sa.r, sx.r, tof, mu, d); if (L) ins.push({ k, c: esc(A, norm(sub(L.v1, sa.v))), vi: sub(L.v2, sx.v) }); } }
    for (let k = 0; k < m; k++) { const tof = fr(tB, k), sb = state(B, t1 + tof);
      for (const d of [1, -1]) { const L = lambert(sx.r, sb.r, tof, mu, d); if (L) outs.push({ k, c: esc(B, norm(sub(L.v2, sb.v))), vo: sub(L.v1, sx.v) }); } }
    let bi = null; for (const p of ins) for (const q of outs) { const c = p.c + q.c; if (bi && c > bi[0] + 3000) continue; const tot = c + flyby(X, p.vi, q.vo).dv; if (!bi || tot < bi[0]) bi = [tot, t1, fr(tA, p.k), fr(tB, q.k)]; }
    if (bi) cands.push(bi); }
  cands.sort((a, b) => a[0] - b[0]); let best = null;
  for (const [, t1, f1, f2] of cands.slice(0, 10)) { const [x, v] = nelder(p => (p[1] > 0 && p[2] > 0) ? gaCost(A, B, X, p[0], p[1], p[2]) : 1e12, [t1, f1, f2], [H / n1, f1 * 0.05, f2 * 0.05], 120);
    if (v < 1e11 && (!best || v < best.dv)) best = { dv: v, t1: x[0], tof1: x[1], tof2: x[2], tof: x[1] + x[2] }; }
  return best;
}

// ---- direct moon exit / intercept (no stop in the parent's low orbit) ---------------------------------------------------------
// Cost for a ship in low orbit of moon Mo (parent P) to leave on a parent-frame hyperbola whose asymptotic excess velocity is w
// (sg = +1: leaving, w = velocity after leaving), or, time-reversed, to arrive with excess velocity w (sg = -1).  The moon may be left at any
// phase (waiting is free) and on any hyperbola orientation: for each phase the flight-path angle is solved so the asymptote is
// exactly w's direction.  The moon's own (possibly retrograde, inclined) velocity enters through the relative speed at the moon.
export function moonExit(P, Mo, w, sg, NP = 180, NG = 40) {
  const wv = sg > 0 ? w : [-w[0], -w[1], -w[2]], vw = norm(wv), s = wv.map(x => x / vw), mu = P.GM; let best = 1e12;
  for (let k = 0; k < NP; k++) {
    const st = stateM(Mo, k * TAU / NP), r = norm(st.r), rh = st.r.map(x => x / r), c = dot(rh, s), al = Math.acos(Math.max(-1, Math.min(1, c)));
    if (al < 1e-5 || al > Math.PI - 1e-5) continue;
    const tv = s.map((x, i) => x - c * rh[i]), tn = norm(tv), th = tv.map(x => x / tn), vs = Math.sqrt(vw * vw + 2 * mu / r), vmE = st.v.map(x => sg * x);
    const f = g => { const vr = vs * Math.sin(g), vt = vs * Math.cos(g), h = r * vt, p = h * h / mu, ec = p / r - 1, es = h * vr / mu, e = Math.hypot(ec, es), nu = Math.atan2(es, ec);
      return [Math.acos(-1 / e) - nu - al, p / (1 + e)]; };
    let g0 = -1.5, [f0] = f(g0);
    for (let j = 1; j <= NG; j++) { const g1 = -1.5 + 3 * j / NG, [f1] = f(g1);
      if (f0 * f1 <= 0) { let a = g0, b = g1, fa = f0; for (let it = 0; it < 30; it++) { const m = (a + b) / 2, [fm] = f(m); if (fa * fm <= 0) b = m; else { a = m; fa = fm; } }
        const g = (a + b) / 2, [, rp] = f(g);
        if (rp >= P.low) { const u = [0, 1, 2].map(i => vs * (Math.sin(g) * rh[i] + Math.cos(g) * th[i])), cst = esc(Mo, norm(sub(u, vmE))); if (cst < best) best = cst; } }
      g0 = g1; f0 = f1; } }
  return best;
}
export const exitPlanet = (A, w) => esc(A, norm(w));
