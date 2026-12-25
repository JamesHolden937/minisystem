# Our own planets: rules and plan for every body

Goal [U]: replace TPR's heightmaps (large features look too big at x2.5) with our own, for all round bodies, keeping about the current maximum heights;
lumpy ones separately. "make the kerbol system get another layer of realism". Mun first. No in-game test until the user asks.
[U] = the user's words or decision, [P] = Claude's proposal.

| File | About |
|---|---|
| this one | rules, map size, how orbit and ground must match |
| `mun.md` | the Mun: map (approved offline), and the crater PQS layer (offline prototype) |
| `kerbin.md` | Kerbin: decisions, climate, rivers, coasts; the whole planet's height and biome maps, offline |
| `erosionNoise.md` | Kerbin's noise layer prototype |
| `worlds.md` | what each world should be; squashed Tylo |

## Size of features [U, 2026-12-24]
**Small features at their real size in km, large ones scaled down with the planet.** User: "the goal is to get small scale features to realistic sizes (so like individual mountains, smaller
craters, all that), but keep large scale scaled down (we have to, or a north america sized continent would take up half of kerbin)". And: "half the reason I'm doing this is because I want
features to not be unusually massive".
- Real size: single mountains, smaller craters, and the like. Scaled down: continents, and by the same reasoning seas and great basins [P].
- Where one ends and the other begins is not decided.
- **Heights a bit over real** [U, 2026-12-24: "we should probably have a rule that relief should be a bit higher than realistic"]: about 1.2 to 1.6 times the real body's relief at the same width in
  km, at every width alike; widths stay real. Why [P]: these worlds are small, so the horizon is near (at the Mun 0.54 of the Moon's distance) and a mountain of real height sinks behind it sooner and looks
  flatter. Why no more: "unusually massive", and slopes too steep to land on. Raise the wide features first: narrow ones make the slopes.
- So never stretch a stock or TPR feature x2.5: that is what made them look too big. Compare with the real body in km, not as a share of the radius.
- Real Moon to compare with [U: "you can also use the real moon as a reference"]: `~/kspfarm/rssro/game/GameData/Sol-Textures/PluginData/03_Earth-System/03-01_Luna/Kopernicus/Luna_VertexHeight.dds`
  (read only; 16384x8192, 16 bit, 128-byte header, 0-65535 = 0-19905.8 m; which way up and where longitude 0 lies is not checked).
  `tools/reliefCheck.py ref FILE.npz` compares relief by feature width in km with it, and looks for straight steps.

## First question for every body [U]
**"What do you think players remember and love about the stock [one]? Keep that, redo everything else."**
- Look at stock, not TPR: `tools/stockMaps.py Body` gives the real stock maps offline (from Parallax's bundle); `renderBody.py Mun
  logs/stockMaps/Body/map.npz sides` shows them (mirrored east-west: `kerbin.md`, Traps).
- **Layout is not identity** [U]: "I doubt people memorize that".
- Use realism to *explain* a world, not to *correct* it [P]: keep the strange fact and find the physics that allows it. Realism goes into surface, light,
  erosion, variety of scale.
- Test per body [P]: a 48-pixel picture without a name must be recognised; same signature colour, one signature shape, same signature experience.
- Live game (TPR) against stock, colour maps: signature colours kept on nearly all. Drifted: Bop (52 -> 137 brightness) and Dres (68 -> 126), both far paler
  than stock. `logs/procMun/stockVsLiveMaps.png`.

## Why JNSQ feels off to the user (2026-12-23: read its GitHub readme, wiki and pictures; not played)
- It corrects the worlds on purpose. Wiki: "urged to forget what you know about the stock planets". 14 of its 30 bodies are new, many of them real ones; Kerbin's
  year is 365 days.
- **Colours gone** (globe pictures; the light differs, so only big gaps count), saturation: Eve 24 -> 7 %, Laythe 39 -> 6, Jool 41 -> 20, Tylo 12 -> 2, Eeloo 8 -> 1;
  Vall and Minmus much darker. Bodies look more alike. Sheet: `logs/procMun/stockVsJnsq.png`.
- **Shapes gone:** Minmus' mint hills and glassy flats, Eeloo's brown cracks, Vall's bright veins, Dres' white-rimmed craters, Bop's lumpiness.
- **Experience gone:** Tylo has air and 0.32 g, Duna too little air for chutes alone, Eeloo has air.
- **JNSQ Reborn** (config files on GitHub, Ataraxia-Mechanica/JNSQ-Reborn): the same worlds, newly lit. Old colour maps for 12 of the 15 stock bodies with a surface
  (new for Kerbin, Laythe, Eve), old height maps for all but Kerbin, same physics, 15 added bodies; new clouds, dust, auroras, ground textures, normal maps.
  If the user finds Reborn just as off, the cause is the worlds, not the rendering (not asked yet).

## Map size and fine detail
- **Direction** (the user agreed to the custom PQS; the 16k cap is a proposal): maps capped at 16k; finer detail computed per vertex by a plugin PQSMod: small craters on airless bodies, map-steered gully noise on
  weathered ones, a few sharp local patches for specific places. The Mun's layer is the first and decides whether the frame rate allows it.
- Heightmaps still go through PQS; the limit of a custom map is pixel size. Kopernicus `UseOnDemandLoader` is already true: maps load per body.
- Mun, 16-bit height (computed): 8k = 380 m/px, 64 MB; 16k = 190 m, 256 MB; 32k = 96 m, 1 GB; 64k = 48 m, 4 GB.
- 15 bodies with surfaces (Jool none; ignore TheMagicBoulder). About 190 m/px: Eve, Kerbin, Tylo 64k; Duna, Vall, Laythe 32k; Moho, Mun, Eeloo 16k;
  Dres, Ike 8k; Minmus, Bop, Pol 4k; Gilly 1k = about 16 GB. **Capped at 16k: about 2.5 GB** (Kerbin 580 m/px).
- Dropped: tiles at 50 m (about 180 GB for all bodies; user: "Is it just me or is 100gb a bit ridiculous"); narrower rows toward the poles (saves
  17-36 %, needs our own map reader, not worth it under 32k).
- Later idea [U], fully procedural: from a seed, simulate the large structure on a coarse grid on first load and cache it, then add detail per point as PQS
  builds. Tiny download, per-save planets. Costs: rewrite in C#/GPU shaders, load time (including baking orbit maps), CPU per vertex. With plain
  Kopernicus, per-save variety is only possible by picking among pre-made seeds at install.
- `data/live/peaks.json` says Duna's peak is 461 m; `visuals.md` says about 6 km. Check before using it.

## Making orbit and ground match (Parallax) [P, user has not said yes]
The Mun's scaled mode is `FromTerrain`: ground textures, blend and reflectance settings apply from orbit too. Gloss is per body; per-place variety comes only
from colour, height and bump maps. The Mun has none, on purpose: `visuals.md`, "Gloss".
**The Mun does this since 2026-12-24, by another road than steps 2 and 4** (its own mod reads the map and adds the detail; its orbit maps are made offline): `mun.md`, "In the game".
Plus: `sphericalModel = True` in `ScaledVersion`, or the relief shows twice from orbit.
1. Export height as 16-bit and colour, 8192+ wide.
2. Use them as the PQS height and vertex colour maps; remove TPR's `Munheight5`, rilles, `_VC1-3` craters, offset, flattening and large noise
   (`TPR/KopernicusFiles/03-1_Mun.cfg`; `MiniSystemTerrain.cfg` multiplies them by 2.5).
3. Add only zero-mean detail smaller than a map pixel.
4. Rebake Color/Height/Bump from the running game (MiniBake + `tools/bake/convert.py`), which writes the matching min/max altitude.
5. New biome map (TPR's names its own seas).

Unverified: how much the ground textures shift our colour. Side effects: vessels landed on the body get buried or float; TPR's surface sites need new
positions.
