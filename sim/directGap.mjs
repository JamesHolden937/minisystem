// node sim/directGap.mjs bodies-try.json: direct (cap 1) planet-pair dv of a try system minus the unpatched one, for the closest pairs.
import fs from 'fs'; import * as X from '../docs/engine.js';
const L = f => JSON.parse(fs.readFileSync(new URL('../docs/' + f, import.meta.url)));
const S = X.makeSystem(L(process.argv[2] || 'bodies-try.json')), st = L('legs-stock.json').pl;
const pairs = (process.argv[3] || 'Duna|Jool,Eve|Jool,Eeloo|Eve,Dres|Kerbin,Eeloo|Jool,Duna|Eeloo').split(',');
for (const k of pairs) { const [a, b] = k.split('|'), pk = X.porkchop(S[a], S[b]); console.log(k.padEnd(12), Math.round(pk.best.dv), st[k][0][1], Math.round(pk.best.dv - st[k][0][1])); }
