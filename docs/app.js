import * as X from './engine.js';
const J = f => fetch(f).then(r => r.ok ? r.json() : null).catch(() => null);
const [bodies, legs, bodiesStock, legsStock, mm, mmStock] = await Promise.all([J('bodies.json'), J('legs.json'), J('bodies-stock.json'), J('legs-stock.json'), J('moons.json'), J('moons-stock.json')]);
legs.mm = mm || {}; if (legsStock) legsStock.mm = mmStock || {};
const S = X.makeSystem(bodies), SS = bodiesStock && X.makeSystem(bodiesStock), DAY = X.DAY, $ = id => document.getElementById(id);
const planetsOrder = ['Moho', 'Eve', 'Kerbin', 'Duna', 'Dres', 'Jool', 'Eeloo'];
const o = []; planetsOrder.forEach(p => { o.push(p); Object.keys(S).filter(n => S[n].parent === p).forEach(m => { o.push(m); Object.keys(S).filter(k => S[k].parent === m).forEach(mm => o.push(mm)); }); });
const isMoon = n => S[n].parent !== 'Sun', retro = n => S[n].spin < 0;
const fmtT = d => d < 10 ? d.toFixed(1) : d < 1000 ? Math.round(d) + '' : d < 100000 ? (d / 1000).toFixed(1) + 'k' : Math.round(d / 1000) + 'k';
const ST = [[44, 96, 196], [40, 160, 90], [240, 210, 50], [240, 130, 40], [200, 50, 50]];
const ramp = t => { const x = Math.min(.9999, Math.max(0, t)) * 4, i = Math.floor(x), u = x - i; return ST[i].map((v, k) => Math.round(v + (ST[i + 1][k] - v) * u)); };
const capOf = v => Math.pow(150, v / 100);
const ancIn = (SY, n) => { const r = [n]; while (SY[r[r.length - 1]].parent !== 'Sun') r.push(SY[r[r.length - 1]].parent); return r; };
function build(cap, ga, legs, SY) {
  const anc = n => ancIn(SY, n);
  const E = [];                                              // [a, b, dv, days, bi-elliptic?, label]
  for (const k in legs.mo) { const [a, b] = k.split('|'), e = legs.mo[k]; E.push([a, b, e[0], e[1], 0, '']); }
  for (const k in legs.mm) { const [a, b] = k.split('|'), e = legs.mm[k]; E.push([a, b, e[0], e[1], 0, 'direct']); }
  for (const k in legs.pl) { const [a, b] = k.split('|'); let e = legs.pl[k][0]; for (const x of legs.pl[k]) if (x[0] <= cap + 1e-9) e = x;
    let c = [a, b, e[1], e[2], e[0] > 1 ? 1 : 0, '']; const g = ga && legs.ga[k];
    if (g) for (const x in g) if (g[x][0] < c[2]) c = [a, b, g[x][0], g[x][1], 0, x]; E.push(c); }
  const R = {};
  o.forEach(s => o.forEach(t => {                            // a route may stop only in low orbits of the two ends' own parent chains, never at a sibling
    const ok = new Set([...anc(s), ...anc(t)]), adj = {}; ok.forEach(n => adj[n] = []);
    E.forEach(([a, b, w, tm, bi, lb]) => { if (ok.has(a) && ok.has(b)) { adj[a].push([b, w, tm, bi, lb]); adj[b].push([a, w, tm, bi, lb]); } });
    const d = {}, tt = {}, p = {}, bi = {}, lb = {}, done = {}; ok.forEach(n => d[n] = 1e18); d[s] = 0; tt[s] = 0; bi[s] = 0;
    for (let i = 0; i < ok.size; i++) { let u = null; ok.forEach(n => { if (!done[n] && (u === null || d[n] < d[u])) u = n; }); if (d[u] >= 1e18) break; done[u] = 1;
      adj[u].forEach(([v, w, tm, b, l]) => { if (d[u] + w < d[v]) { d[v] = d[u] + w; tt[v] = tt[u] + tm; p[v] = u; bi[v] = bi[u] || b; lb[v] = l; } }); }
    let path = t, cur = t; const parts = [t]; while (cur !== s) { const pr = p[cur]; parts.unshift(pr, lb[cur] === 'direct' ? '(direct moon intercept)' : lb[cur] ? `(${lb[cur]} flyby)` : ''); cur = pr; }
    R[s + '|' + t] = [d[t], tt[t], parts.filter(Boolean).join(' > '), bi[t]]; }));
  return R;
}
const DIV = [[40, 90, 200], [235, 235, 232], [210, 60, 50]];            // diverging: blue cheaper, red dearer
const dramp = t => { const x = Math.min(1, Math.max(0, t)) * 2, i = Math.min(1, Math.floor(x)), u = x - i; return DIV[i].map((v, k) => Math.round(v + (DIV[i + 1][k] - v) * u)); };
function draw() {
  const cap = capOf(+$('cap').value), mode = $('mode').value, ga = $('ga').checked;
  const RP = build(cap, ga, legs, S), RS = legsStock ? build(cap, ga, legsStock, SS) : null, diff = mode === 'diff' && RS, R = mode === 'stock' && RS ? RS : RP;
  if (diff) return drawDiff(RP, RS, cap);
  $('capo').textContent = cap < 1.05 ? '1.0x, direct only' : cap.toFixed(1) + 'x outer orbit';
  const dv = [], ts = []; o.forEach(a => o.forEach(b => { if (a != b) { dv.push(R[a + '|' + b][0]); ts.push(Math.log10(1 + R[a + '|' + b][1])); } }));
  const dl = Math.min(...dv), dh = Math.max(...dv), tl = Math.min(...ts), th = Math.max(...ts);
  $('dr').textContent = (dl / 1000).toFixed(1) + ' to ' + (dh / 1000).toFixed(1) + ' km/s'; $('tr').textContent = fmtT(10 ** tl - 1) + ' to ' + fmtT(10 ** th - 1) + ' d';
  const nm = x => x + (retro(x) ? ' ↺' : '');
  let s = '<table class="m"><tr><th style="width:66px"></th>' + o.map(p => `<th class="${isMoon(p) ? 'moon' : ''}">${nm(p)}</th>`).join('') + '</tr>';
  o.forEach((a, i) => { s += `<tr><th class="r ${isMoon(a) ? 'moon' : ''}">${nm(a)}</th>`;
    o.forEach((b, j) => { if (i == j) { s += '<td style="background:var(--neu)"></td>'; return; }
      const r = R[a + '|' + b], up = j > i, t = up ? (Math.log10(1 + r[1]) - tl) / (th - tl || 1) : (r[0] - dl) / (dh - dl || 1), c = ramp(t), lum = c[0] * .3 + c[1] * .6 + c[2] * .1;
      s += `<td title="${a} to ${b}\n${Math.round(r[0])} m/s, ${Math.round(r[1])} Kerbin days\n${r[2]}${r[3] ? '\n(bi-elliptic leg used)' : ''}${r[2].includes('flyby') ? '\n(gravity assist used)' : ''}" style="background:rgb(${c});color:${lum < 125 ? '#fff' : '#1f1f1f'};${r[3] ? 'text-decoration:underline;' : ''}${r[2].includes('flyby') ? 'font-style:italic;font-weight:600;' : ''}">${up ? fmtT(r[1]) : (r[0] / 1000).toFixed(1)}</td>`; });
    s += '</tr>'; });
  $('mx').innerHTML = s + '</table>';
}
function drawDiff(RP, RS, cap) {
  $('capo').textContent = cap < 1.05 ? '1.0x, direct only' : cap.toFixed(1) + 'x outer orbit';
  const nm = x => x + (retro(x) ? ' ↺' : ''); let nc = 0, nd = 0, sp = 0, sd = 0, mx = 1000;
  o.forEach(a => o.forEach(b => { if (a != b) { const d = RP[a + '|' + b][0] - RS[a + '|' + b][0]; mx = Math.max(mx, Math.abs(d)); } }));
  let s = '<table class="m"><tr><th style="width:66px"></th>' + o.map(p => `<th class="${isMoon(p) ? 'moon' : ''}">${nm(p)}</th>`).join('') + '</tr>';
  o.forEach((a, i) => { s += `<tr><th class="r ${isMoon(a) ? 'moon' : ''}">${nm(a)}</th>`;
    o.forEach((b, j) => { if (i == j) { s += '<td style="background:var(--neu)"></td>'; return; }
      const p = RP[a + '|' + b], q = RS[a + '|' + b], up = j > i, d = p[0] - q[0], r = p[0] / q[0], tr = p[1] / q[1];
      if (!up) { nd++; sd += d; if (d < 0) nc++; }
      const t = up ? 0.5 + Math.log(tr) / Math.log(30) / 2 : 0.5 + d / mx / 2, c = dramp(t), lum = c[0] * .3 + c[1] * .6 + c[2] * .1;
      s += `<td title="${a} to ${b}\npatched ${Math.round(p[0])} m/s, ${Math.round(p[1])} d\nunpatched ${Math.round(q[0])} m/s, ${Math.round(q[1])} d\n${p[2]}\n(unpatched: ${q[2]})" style="background:rgb(${c});color:${lum < 125 ? '#fff' : '#1f1f1f'}">${up ? (tr >= 10 ? Math.round(tr) : tr.toFixed(1)) + '×' : (d > 0 ? '+' : '') + (d / 1000).toFixed(1)}</td>`; });
    s += '</tr>'; });
  $('mx').innerHTML = s + '</table>';
  $('dr').textContent = `${nc} of ${nd} routes cheaper; mean ${(sd / nd / 1000 >= 0 ? '+' : '')}${(sd / nd / 1000).toFixed(2)} km/s`; $('tr').textContent = 'time ratio patched / unpatched';
}
$('cap').oninput = draw; $('ga').onchange = draw; $('mode').onchange = draw; draw();

// ---- inspector --------------------------------------------------------------------------------------------------------------
const pairs = []; o.forEach(a => o.forEach(b => { if (a !== b && S[a].parent === S[b].parent) pairs.push([a, b]); }));
const froms = [...new Set(pairs.map(p => p[0]))]; $('from').innerHTML = froms.map(n => `<option>${n}</option>`).join('');
function fillTo() { const f = $('from').value; $('to').innerHTML = pairs.filter(p => p[0] === f).map(p => `<option>${p[1]}</option>`).join(''); }
$('from').onchange = fillTo; $('from').value = 'Kerbin'; fillTo(); $('to').value = 'Duna';
function run(job) { $('out').textContent = 'working...'; setTimeout(job, 20); }
$('go').onclick = () => run(() => {
  const A = S[$('from').value], B = S[$('to').value], t = performance.now(), pk = X.porkchop(A, B, { n1: 110 }), cv = $('pc'), g = cv.getContext('2d');
  const w = cv.width, h = cv.height, cw = w / pk.n0, ch = h / pk.n1, lo = pk.best.dv, hi = lo * 2.5;
  g.clearRect(0, 0, w, h);
  for (let i = 0; i < pk.n0; i++) for (let j = 0; j < pk.n1; j++) { const v = pk.grid[i][j]; g.fillStyle = isNaN(v) ? '#888' : `rgb(${ramp((Math.min(v, hi) - lo) / (hi - lo))})`; g.fillRect(i * cw, h - (j + 1) * ch, Math.ceil(cw), Math.ceil(ch)); }
  const px = pk.best.t0 / pk.H * w, py = h - (pk.best.tof - pk.t1) / (pk.t2 - pk.t1) * h; g.fillStyle = '#fff'; g.strokeStyle = '#000'; g.beginPath(); g.arc(px, py, 5, 0, 7); g.fill(); g.stroke();
  $('out').innerHTML = `${A.name} to ${B.name}: best <b>${Math.round(pk.best.dv)} m/s</b>, depart day ${(pk.best.t0 / DAY).toFixed(1)}, flight ${(pk.best.tof / DAY).toFixed(1)} days (scan ${(pk.H / DAY).toFixed(0)} days, ${Math.round(performance.now() - t)} ms).`;
});
$('bi').onclick = () => run(() => {
  const A = S[$('from').value], B = S[$('to').value], cap = capOf(+$('cap').value), t = performance.now();
  const rmax = Math.max(A.sma * (1 + A.ecc), B.sma * (1 + B.ecc)), lim = A.parent === 'Sun' ? Infinity : 0.95 * S[A.parent].soi / rmax, cc = Math.min(Math.max(cap, 1.2), lim);
  const r = X.biOptimize(A, B, cc, { rbMax: A.parent === 'Sun' ? undefined : 0.95 * S[A.parent].soi, samples: 6000 });
  $('out').innerHTML = `${A.name} to ${B.name} bi-elliptic, apoapsis cap ${cc.toFixed(1)}x: <b>${Math.round(r.dv)} m/s</b>, apoapsis ${r.ratio.toFixed(1)}x the outer orbit, flight ${(r.tof / DAY).toFixed(0)} days, phasing relaxed (${Math.round(performance.now() - t)} ms).`;
});
$('go').click();

$('assist').onclick = () => run(() => {
  const A = S[$('from').value], B = S[$('to').value]; if (A.parent !== 'Sun' || B.parent !== 'Sun') { $('out').textContent = 'Gravity assists are modelled between planets only.'; return; }
  const t = performance.now(), rows = Object.keys(S).filter(n => S[n].parent === 'Sun' && n !== A.name && n !== B.name).map(n => [n, X.gaSearch(A, B, S[n], { m: 36 })]).filter(r => r[1]).sort((a, b) => a[1].dv - b[1].dv);
  $('out').innerHTML = `${A.name} to ${B.name}, one powered flyby: ` + rows.map(([n, r]) => `${n} <b>${Math.round(r.dv)} m/s</b> (${(r.tof / DAY).toFixed(0)} d)`).join(', ') + ` (${Math.round(performance.now() - t)} ms).`;
});
