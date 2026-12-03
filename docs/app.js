import * as X from './engine.js';
const [bodies, legs] = await Promise.all([fetch('bodies.json').then(r => r.json()), fetch('legs.json').then(r => r.json())]);
const S = X.makeSystem(bodies), DAY = X.DAY, $ = id => document.getElementById(id);
const planetsOrder = ['Moho', 'Eve', 'Kerbin', 'Duna', 'Dres', 'Jool', 'Eeloo'];
const o = []; planetsOrder.forEach(p => { o.push(p); Object.keys(S).filter(n => S[n].parent === p).forEach(m => { o.push(m); Object.keys(S).filter(k => S[k].parent === m).forEach(mm => o.push(mm)); }); });
const isMoon = n => S[n].parent !== 'Sun', retro = n => S[n].spin < 0;
const fmtT = d => d < 10 ? d.toFixed(1) : d < 1000 ? Math.round(d) + '' : d < 100000 ? (d / 1000).toFixed(1) + 'k' : Math.round(d / 1000) + 'k';
const ST = [[44, 96, 196], [40, 160, 90], [240, 210, 50], [240, 130, 40], [200, 50, 50]];
const ramp = t => { const x = Math.min(.9999, Math.max(0, t)) * 4, i = Math.floor(x), u = x - i; return ST[i].map((v, k) => Math.round(v + (ST[i + 1][k] - v) * u)); };
const capOf = v => Math.pow(150, v / 100);
function build(cap) {
  const adj = {}; o.forEach(n => adj[n] = []);
  for (const k in legs.mo) { const [a, b] = k.split('|'), e = legs.mo[k]; adj[a].push([b, e[0], e[1], 0]); adj[b].push([a, e[0], e[1], 0]); }
  for (const k in legs.pl) { const [a, b] = k.split('|'); let e = legs.pl[k][0]; for (const x of legs.pl[k]) if (x[0] <= cap + 1e-9) e = x; const bi = e[0] > 1 ? 1 : 0; adj[a].push([b, e[1], e[2], bi]); adj[b].push([a, e[1], e[2], bi]); }
  const R = {};
  o.forEach(s => { const d = {}, t = {}, p = {}, bi = {}, done = {}; o.forEach(n => d[n] = 1e18); d[s] = 0; t[s] = 0; bi[s] = 0;
    for (let i = 0; i < o.length; i++) { let u = null; o.forEach(n => { if (!done[n] && (u === null || d[n] < d[u])) u = n; }); done[u] = 1;
      adj[u].forEach(([v, w, tm, b]) => { if (d[u] + w < d[v]) { d[v] = d[u] + w; t[v] = t[u] + tm; p[v] = u; bi[v] = bi[u] || b; } }); }
    o.forEach(n => { const path = [n]; while (path[0] !== s) path.unshift(p[path[0]]); R[s + '|' + n] = [d[n], t[n], path.join(' > '), bi[n]]; }); });
  return R;
}
function draw() {
  const cap = capOf(+$('cap').value), R = build(cap);
  $('capo').textContent = cap < 1.05 ? '1.0x, direct only' : cap.toFixed(1) + 'x outer orbit';
  const dv = [], ts = []; o.forEach(a => o.forEach(b => { if (a != b) { dv.push(R[a + '|' + b][0]); ts.push(Math.log10(1 + R[a + '|' + b][1])); } }));
  const dl = Math.min(...dv), dh = Math.max(...dv), tl = Math.min(...ts), th = Math.max(...ts);
  $('dr').textContent = (dl / 1000).toFixed(1) + ' to ' + (dh / 1000).toFixed(1) + ' km/s'; $('tr').textContent = fmtT(10 ** tl - 1) + ' to ' + fmtT(10 ** th - 1) + ' d';
  const nm = x => x + (retro(x) ? ' ↺' : '');
  let s = '<table class="m"><tr><th style="width:66px"></th>' + o.map(p => `<th class="${isMoon(p) ? 'moon' : ''}">${nm(p)}</th>`).join('') + '</tr>';
  o.forEach((a, i) => { s += `<tr><th class="r ${isMoon(a) ? 'moon' : ''}">${nm(a)}</th>`;
    o.forEach((b, j) => { if (i == j) { s += '<td style="background:var(--neu)"></td>'; return; }
      const r = R[a + '|' + b], up = j > i, t = up ? (Math.log10(1 + r[1]) - tl) / (th - tl || 1) : (r[0] - dl) / (dh - dl || 1), c = ramp(t), lum = c[0] * .3 + c[1] * .6 + c[2] * .1;
      s += `<td title="${a} to ${b}\n${Math.round(r[0])} m/s, ${Math.round(r[1])} Kerbin days\n${r[2]}${r[3] ? '\n(bi-elliptic leg used)' : ''}" style="background:rgb(${c});color:${lum < 125 ? '#fff' : '#1f1f1f'};${r[3] ? 'text-decoration:underline;' : ''}">${up ? fmtT(r[1]) : (r[0] / 1000).toFixed(1)}</td>`; });
    s += '</tr>'; });
  $('mx').innerHTML = s + '</table>';
}
$('cap').oninput = draw; draw();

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
