# Own procedural planets: findings (2026-12-22/23)

Goal (user): replace TPR's heightmaps (large features look too big at x2.5) with our own, for all round bodies, keeping about the current maximum
heights; lumpy ones separately. Mun first. No in-game test until the user asks.

## First question for every body [U, 2026-12-23]
**"What do players remember and love about the stock one? Keep that, redo everything else."** Look at stock, not TPR: `tools/stockMaps.py Body` gives the real stock maps offline
(from Parallax's bundle), `renderBody.py Mun logs/stockMaps/Body/map.npz sides` shows them.
**Layout is not identity** [U]: "I doubt people memorize that". The goal [U]: "make the kerbol system get another layer of realism".

### Why JNSQ feels off (looked at 2026-12-23: its GitHub readme, wiki, wiki pictures; not played, forum behind a bot check)
- It says so itself. Wiki home: "urged to forget what you know about the stock planets"; it removes the stock system's "whimsical" illogic and lists Eve no longer being purple. Readme: for players who
  don't care for "stockalike". 14 of its 30 bodies are new (wiki list without the Sun), many are real ones: Lindor = Saturn/Neptune, Huygen = Titan, Nara = Planet 9; Kerbin's year is 365 days.
- **Signature colours gone** (globe pictures, stock tour against wiki; light differs, so only the big gaps count): saturation Eve 24 -> 7 %, Laythe 39 -> 6 %, Jool 41 -> 20 %, Tylo 12 -> 2 %,
  Eeloo 8 -> 1 %; Vall and Minmus much darker. Bodies look more alike: colour distance to the nearest neighbour 0.028 -> 0.020.
- **Signature shapes gone:** Minmus' mint hills and glassy flats, Eeloo's brown cracks, Vall's bright veins, Dres' white-rimmed craters, Bop's lumpiness (now "round").
- **Signature experience gone:** Tylo has air and 0.32 g ("cannot keep its reputation as a gravity bully"), Duna too little air for chutes alone, Eeloo has air.
- **JNSQ Reborn** (read 2026-12-23: the config files on GitHub, Ataraxia-Mechanica/JNSQ-Reborn; no in-game pictures seen, not played): the same worlds, newly lit. Its Parallax orbit config loads
  the old JNSQ colour maps for 12 of the 15 stock bodies with a surface (new colours only for Kerbin, Laythe, Eve; nobody checked whether Eve is purple again) and the old height maps for all but
  Kerbin. Tylo still has 0.32 g and 0.2 atm, Duna 0.04 atm, Minmus its brown half; 15 added bodies have files; calendar starts 1 January 2001 by default. New are clouds, dust, auroras, ground
  textures (Parallax's stock set) and normal maps. So better visuals do not cure it: **if the user finds Reborn just as off, the cause is the worlds, not the rendering** (not asked yet).
- A forum user, in a search excerpt, also says many JNSQ bodies look alike and compares them to RSS's dull moons. One voice, not a survey.
- Lesson [P]: JNSQ used realism to *correct* the worlds. Use it to *explain* them: keep the strange fact, find the physics that allows it. Realism goes into surface, light, erosion, variety of scale.
- Test per body [P]: a 48-pixel picture without a name must be recognised; same signature colour, one signature shape, same signature experience. Sheet: `logs/procMun/stockVsJnsq.png`.
- Live game (TPR) against stock, colour maps: signature colours kept on nearly all. Drifted: Bop (52 -> 137 brightness) and Dres (68 -> 126), both far paler than stock. `logs/procMun/stockVsLiveMaps.png`.

### Mun: answer [P; the user let the third version be built on it, 2026-12-23]
- Keep: (1) pure grey, 1.7 % saturation (start version 5 %, rewrite 8 %); (2) craters everywhere, also inside the dark areas; (3) a few huge, round, dark, flat-floored craters, three of
  them with a canyon for a tail; (4) dark = low, pale = high, mottled borders without a line; (5) crater pairs in dark smudges; (6) rugged pale poles; (7) stone arches and Armstrong memorial
  (players name them; whether TPR's Mun still has them is unchecked); (8) the first landing: looks flat, then the lander tips or slides.
- Redo: the equal-sized dots, basin walls and floors, canyon walls, highland relief (the start version's was liked), the poles' map smear.
- Drop: seas in a chain, lava patchwork, long rays, blue and brown, the great mountain range.
- Big craters in the stock map (lat, lon; read by eye): 14, -111; 64, -57; -40, -95; -10, -169; with canyon tails: 4, -33 (north), 6, 60 (west), -20, 135 (north). Pair: 19, 137 and 18, 146.
- **Correction, measured:** the live (TPR) Mun follows stock's layout. All seven big stock craters above are low ground there too, in the same places; correlation with stock, blurred to
  8 deg: height +0.65, colour +0.71 without any shift (start version -0.08 / -0.16, rewrite +0.10 / -0.20). Six of the seven are dark; the one at -10, -169 has a pale ray crater in it.
- [U] likes the live Mun's look and finds it "fairly realistic", hard to get with the stock look; does not want "the jnsq trap" (too different). (Proposal "same layout as stock"
  withdrawn: user finds absolute layout unimportant.)
- Slopes, same scale: stock 39 % under 5 deg, 12 % over 15; start version 35 / 27; rewrite 57 / 15; TPR now 32 / 29. So stock already is gentle, by its flat basins.

## Mun prototype (offline; nothing in game reads it). Third version, 2026-12-23
- **Philosophy [U]:** "make it feel like the mun, but also feel real and believable ... keep the vibe, but make it believable". Also: things must look logical, "not placed by noise"; less
  intimidating than the Moon (first stop), but no "grey pickleball". The user found the start-of-session version (`78f0835`) "mostly fine" and the rewrite (`72210ab`) worse. This version = `78f0835` refined.
- `tools/procMun.py [--seed N] [--out F]` -> `.npz` (4096x2048 height, colour, lava mask; 45 s, cupy; two runs agree to 2 mm). `tools/renderBody.py Mun F WHAT` -> `WHAT.png` beside it:
  `sides`, `thumbs`, `compare`, `shine`, `close LAT LON KM`, `ground LAT LON HEADING ALT`, `slopes`. Parallax's orbit light formula and cast shadows, no ground textures.
- **From the Mun:** pure grey; seven great round craters with flat dark floors plus a pair in one smudge (`GREAT`, `TWINS`: stock's places as starting points, each moves to the nearest pale
  open ground); up to four of them with a canyon tail; dark = low, pale = high. **From the Moon:** the causes. Lava fills a great crater, spills towards lower ground and cuts
  the canyon (its bed only falls); loose rock slides above 34 deg; dust mixing softens a border by a few km, no more (`garden`).
- **Shores [U's idea]:** "a very jagged and uneven shore, like alaskan fjords ... on average water seems to blend into land, but it doesn't". Fits lava: fjords are drowned valleys, and thin lava drowns
  valleys as water does (the Mun's were ploughed by basin ejecta, not cut by ice). `valleys`: hills, then five sizes of steep-sided valleys running down to the basin, each feeding the next larger;
  then the flood. Lava hides what it covers, so the edge is sharp. This replaced blotchy borders, which left ghost patches and squiggles.
- **Numbers, seed 1:** dark/pale brightness (10th / 90th percentile) 0.46, stock 0.47; saturation 2.1 %, stock 1.6, start version 5.1; brightness median 135, stock 110, live 128. Under 5 deg 37 %, over
  15 deg 25 % (stock 39 / 12, live 32 / 29). Heights 4.0-20.6 km as now. Lava 22 %. "Too stark" came from hard straight borders and colour, not from the range: the start version already had 0.49.
- Shore length grew only 11 % (seed 1) and the box-counting dimension from 1.16 to 1.18, but both count the smooth walls of great and drowned craters too; judge shores by eye.
- **Places, seed 1** (lat, lon): canyons from the great craters at 6, 60 (182 km long, 3.9 km deep, runs west like stock's); -31, 158 (190 km); 44, -119 (113 km, 4.9 km deep); 60, -26 (97 km). Fjord coasts
  10, 160 and 5, -20. All great craters: printed by the script. Any change in the random order moves them. Which longitude faces Kerbin is still unchecked.
- **Learned by trying:**
  - Coasts come from lava level against real relief. Age = diffusion of height and colour between epochs, not a "freshness" factor per crater.
  - Rockfall must be a conserving flux between neighbours that stops on gentle ground; the first version blurred everything into cotton lumps. Slide first, then cut gullies.
  - Height limits: sink whole highlands and shrink whole ranges; a plain soft limit planes the summits flat.
  - Valleys must follow the basins, not every bowl (craters became daisies), stop on level ground (they met in stars) and vary along the coast (evenly spaced inlets made a gear wheel).
  - Gullies wider than 7 km only in mountains: on a crater wall they look like a bottle cap.
  - Swirls opposite the last impact (real on the Moon) looked like noise: removed. When a pattern looks wrong, snapshot one patch after every build step; two guesses at the cause were wrong before that.
  - The 48-pixel thumbnail (`thumbs`) shows faults that the large globe hides.
- Weak spots: pixels are 767 m, so the ground is blurry from the cockpit; the pale land at 25, -20 between dark seas is still the starkest place.
- Seeds 1, 3 and 4 give a sound Mun (seed 2 last seen two steps earlier). 50-75 s when three run at once.

### Why the Mun looks like plastic from orbit in the game (Parallax's shader source read on GitHub, 2026-12-23; not tested in game)
- `Gameslinx/Parallax-Continued`, `ParallaxScaled.shader` + `ParallaxGlobalFunctions.cginc`: light = colour map x lambert^`_Hapke` + highlight^`_SpecularPower` x `_SpecularIntensity` + sky reflection x `_EnvironmentMapFactor`,
  the last two times the **ground texture's** alpha. The line that would mix in the colour map's alpha is commented out: **a roughness map for the orbit view is impossible with this shader.**
- Live values for the Mun: `_Hapke 0.88`, `_SpecularPower 15`, `_SpecularIntensity 0.3`, `_EnvironmentMapFactor 1`: a broad sheen and a ball's shading.
- **[P] Fix, not applied:** in the Mun's `ParallaxScaledProperties` a `TerrainMaterialOverride` (orbit only) with `_Hapke` about 0.6, `_SpecularIntensity` about 0.02 and a low `_EnvironmentMapFactor`.
  Preview: `logs/procMun/shine.png` (it leaves out the ground texture's alpha and the reflection, so the real sheen may be weaker or stronger). Would help today's Mun and other airless bodies too.

## Parallax Continued, orbit to ground
- The Mun's scaled mode is `FromTerrain`: ground textures, blend and reflectance settings apply from orbit too. Shininess/roughness are per body;
  per-place variety comes only from colour, height and bump maps (from `ParallaxContinued.dll` and `ScaledShaderBank.cfg`).
- Plan to make orbit and ground match (proposed, user has not said yes):
  1. Export height as 16-bit and colour, 8192+ wide.
  2. Use them as the PQS height and vertex colour maps; remove TPR's `Munheight5`, rilles, `_VC1-3` craters, offset, flattening and large noise
     (`TPR/KopernicusFiles/03-1_Mun.cfg`; MiniSystemTerrain.cfg multiplies them by 2.5).
  3. Add only zero-mean noise smaller than a map pixel.
  4. Rebake Color/Height/Bump from the running game (MiniBake + `tools/bake/convert.py`), which writes the matching min/max altitude.
  5. New biome map (TPR's names its own seas).
- Unverified: how much the ground textures shift our colour. Side effects: vessels landed on the Mun get buried or float; TPR's surface sites need
  new positions.

## Custom PQS for the Mun: plan [P, 2026-12-23; user: "if you think it's good we can move onto custom PQS"; nothing built]
- Facts: BurstPQS and KSPBurst are already in the live game. The Mun's PQS goes to maxLevel 12 (`03-1_Mun.cfg`): 785 km / 4096 / 15 cells = **about 13 m between vertices**; the map has 767 m.
- The layer adds only what the map lacks (below about 2 pixels), averaging zero, so orbit and ground agree: (1) craters from about 2 km down to 40 m, same size law and shapes as `small_craters`,
  fewer on lava (younger) by the lava mask; (2) gullies on steep slopes, the erosion kernel; (3) fine roughness, less on lava. Needs height, slope and lava mask per vertex.
- Order: offline C++ first, like `tools/erosion/` (ground pictures, ns per vertex); then the same code as a BurstPQS job; then a game test for frame rate, when the user asks for one.

## Resolution and storage (computed, not measured)
- Heightmaps still go through PQS; the limit of a custom map is pixel size. Kopernicus `UseOnDemandLoader` is already true: maps load per body.
- Mun, 16-bit height: 8k = 380 m/px, 64 MB; 16k = 190 m, 256 MB; 32k = 96 m, 1 GB; 64k = 48 m, 4 GB.
- 15 bodies with surfaces (Jool none; ignore TheMagicBoulder). About 190 m/px: Eve, Kerbin, Tylo 64k; Duna, Vall, Laythe 32k; Moho, Mun, Eeloo 16k;
  Dres, Ike 8k; Minmus, Bop, Pol 4k; Gilly 1k = about 16 GB. **Capped at 16k: about 2.5 GB** (Kerbin 580 m/px).
- Narrower rows toward the poles (halve width only, above 60 deg): saves 17 %, many bands up to 36 %. Needs our own map reader; not worth it under 32k.
- Tiles at 50 m: memory-mapped blocks + read-ahead + coarse copies would likely avoid stutter (untested), but all bodies are about 180 GB, and
  generating them needs a tiled generator. User: "Is it just me or is 100gb a bit ridiculous". Dropped in favour of 16k + computed detail.

## Direction discussed (no decision yet)
- Maps capped at 16k, fine detail computed: live crater stamping (plugin PQSMod) on airless bodies, map-steered noise/gully filters on weathered
  ones, a few sharp local patches for specific places.
- Fully procedural (user's idea): from a seed, simulate the large structure on a coarse grid on first load and cache it (basins and lava; on Kerbin
  tectonics, erosion, climate), then add fine detail per point as PQS builds. Tiny download, per-save planets. Noise alone can't make rivers that join
  or lakes in real hollows. Costs: rewrite in C#/GPU shaders, load time (including baking orbit maps), CPU cost per vertex.
- **Proposed next test:** stamp small craters live on the Mun and measure frame rate on a fast low pass (farm instance). This decides the route.
- Kerbin erosion, if done: stream power on a cubed sphere, not on the lon/lat image.
- Per-save variety with plain Kopernicus: only by picking among pre-made seeds at install.
- `data/live/peaks.json` says Duna's peak is 461 m; terrain notes say about 6 km. Check before using it.

## Erosion-like PQS noise for Kerbin (2026-12-23, offline prototype; nothing in game reads it)
- Code: `tools/erosion/erosionNoise.h` (the algorithm), `biomes.h` (11 recipes), `demo.cpp` (standalone renderer, simulation, cost, drainage check).
  `.venv/bin/python tools/erosion/demo.py sheet | compare Mountains .. | bench | stats` -> `logs/erosion/`. No KSP needed.
- **Method:** stripes that run down the slope the map already has, added as ridges and gullies, then repeated at half the size on the new slope, so small
  gullies branch off big ones (after Clay John's and Rune Skovbo Johansen's gully filters). Carried by the 4 corners of a 3D simplex cell, not 16 cells of
  a 2D grid: no seams or poles. The same kernel steered by wind, ice flow or the slope's contour makes dunes, drumlins, sastrugi, rifts, crevasses.
  Rock beds (badlands) are a step function of altitude after the gullies.
- **What made it work:** gully depth proportional to the slope (constant depth looked like crumpled paper), and a map that already has valleys. Noise only
  sharpens and branches the map's drainage; it cannot join rivers. So the height map must come from an erosion simulation. The demo does that at 580 m/px
  (a 16k Kerbin map); its look on TPR's current map is untested.
- **Cost**, ns per vertex, one core, C++ (gcc, AVX2), without reading map and gradient: every biome 20-54 when the loop runs 8 vertices at a time
  (deserts dearest), about 135-360 one by one. A C++ port of Kerbin's current 45-octave stack: 1390 one by one, about 820-1120 as gcc compiles it (`pow` and
  the octave feedback stop it); 45 of its octaves fully vectorised would be about 225. Border zones run two or more recipes. Not measured in KSP/Burst.
- To stay vectorised: everything inlined, constant octave counts, one loop per recipe, no `std::min/max` nested by reference, no unsigned-to-float
  conversion, no `atan2f`. One of these alone costs a factor of 7. In Burst: sort a quad's vertices by biome, or run each recipe over the whole quad.
- Compared on the same map: the current stack adds only fine grain (amplitude scaled to the biome, not the game's exact values); slope-damped fbm makes
  lumps and pits; undrained hollows on a 38 m grid in the mountains: 1.8 m current, 11.4 m damped, 1.5 m new, 0 real simulation.
  In deserts, tundra, ice shelf and seabed the new noise has more hollows than the current stack (dunes, kettles, rifts and hills are meant to).
- Kerbin's finest vertices are about 38 m apart (radius 1500 km, maxLevel 12, assuming 15 cells per quad side), so the smallest gullies are about 100-200 m wide; finer needs maxLevel 13+.
- Needs from the game side: height **and slope** of the map per vertex (cubic B-spline gives both), biome weights per vertex, a plugin PQSMod (Kopernicus
  cannot do this by cfg) with a BurstPQS job.
- Weak spots: grasslands are gentle, benches in badlands show as short broken cliffs, dune crests have sharp kinks, colours are only for the pictures.

## Body identities (discussion 2026-12-23; ideas, nothing built)
- **Readable version of all this, with open decisions and checks:** https://claude.ai/artifact/VUAgFUaShruce4mwNtiiRw (Claude doc "Minisystem world design", 2026-12-23, the user's;
  they may edit it, so read it before designing a body). Its "Reference list" holds every reference with its status, and draft report texts.
- User: too many stock bodies look like "gray rocks with holes on them"; every body should be interesting and worth visiting, keeping the stock vibe.
- User's ideas: Dres gets an equatorial ridge like Iapetus; Tylo an oblate spheroid with 1 g at the equator and about 1.5 g at the poles; Vall a mountainous
  snowball with cracks and shiny flat ice at their bottom.
- **Tylo, numbers chosen by the user (2026-12-23):** 2 g at the poles, spin such that the ground leans at most 10 deg, mass below Eve's; 25 % wider than tall.
  `tools/oblateTylo.py` solves it: equator 1500 km, poles 1200 km, GM 2.8243e13 (55 % of Eve, x1.60 today), day 6203.3 s, 1.12 g at the equator; steepest lean
  10.0 deg at latitude 40, always downhill towards the poles. Ideal landing: 2820 m/s at the equator with the spin (5860 against), 4850 at the poles.
  User: mid latitudes may be made inhospitable to landing, to encourage exploring on the ground.
- **Tested in KSP** (oblate0, plain ball without terrain; `tools/farm/oblateTest.py`): felt gravity as designed at five latitudes; ground within 1 m; landed ships
  stay put, also through 800 s of x100-class warp (factor 4); an orbit 15 km above the equator ground is stable and warps. Upright probe holds on 7 and 10 deg; a bare
  probe lying on its side crept downhill at 0.8 m/s at one of ten spots (lat 20, lon 30; repeatable; likely rolling, not confirmed). KSP counts altitude from the poles' level: the equator ground reads
  300 km. Needed: `inverseRotThresholdAltitude`, PQS / ScaledVersion fades above 300 km (values in the script).
- Shape: five stacked `VertexHeightOblate` (cos^2 .. cos^10) fit the ellipsoid to 1.4 m. This Kopernicus has no VertexHeightOblateAdvanced.
- `check.py` with the new mass: ALL OK; tightest Tylo-Vall x1.09 (was 1.27), SOI x1.21. The check knows nothing of the 300 km bulge.
- Not tested: legged landers, rovers, tall ships, real terrain on top, Parallax, the ground-to-orbit mesh switch up close, science altitude borders, polar low orbits.
- Proposed by Claude, not judged: Minmus as a captured, evaporating comet (terraced shores, pits); craters as the main feature only on Mun and Tylo.
- Clash seen in the stock pictures: stock Eeloo already is a pale ball with a network of brown cracks, so cracked Vall needs Eeloo to change (or differ clearly).
- TPR's Ike has an equatorial bulge (`VertexHeightOblate`, 5.6 km, pow 20): same mod could make the Dres ridge; remove it from Ike then.
- Stock reference pictures: `logs/stockTour/` (not in git): stock size, Parallax + Scatterer, no clouds, no TPR. Remake: `tools/farm/stock0.toml`, `stockTour.py`,
  `contactSheet.py`. stock0 uses under 4 GB of GPU memory at the space centre; kspfarm refused it until a run had measured it (user: "just run it").
- User's reactions to the stock pictures (2026-12-23): Gilly looks like a mini Bop and solid, should almost certainly not be solid; coastlines on all ocean
  worlds "really dull"; Duna "could definitely use shield volcanoes"; Dres and Vall "really need help"; Pol and Ike ok but unclear what they are meant to be;
  Moho "just looks like a dirt ball".
- Pol (proposed, not judged): dead; frozen sulphur fountains as spikes, sulphur pools between. Gilly: rubble pile. Ike: shattered and re-assembled. Moho: scorched metal,
  lava plains with columns, long cliffs. Duna: 3-4 shield volcanoes, one giant (12-15 km would break the "keep maximum heights" rule: ask).
- Vall mountains (proposed): tilted ice slabs along the cracks, plume snow, straight slide marks; no branching valleys. Whether Vall takes Eeloo's cracks: unanswered.
- Laythe: user wants a freezing archipelago, "frigid, beautiful, and isolated", clearly alien landforms, but not as little land as 5 %. Proposed: ring islands (flooded
  calderas), giant tidal steps, stone towers, arcs; about 12 % land, clustered (current map 24 %, Kerbin 46 %).

### Design talk, 2026-12-23 (nothing built). [U] = user's idea or decision, [P] = Claude's proposal, not judged unless noted
- **Approach:** [U] keep each world's vibe, change much else; JNSQ "ended up feeling too different". [P] exaggerate what players remember, invent where they remember nothing;
  colour and brightness are the strongest cue. One sentence per world. Mysteries funny and deadpan, never creepy [U: creepy doesn't belong in KSP]. Game descriptions: `Squad/Localization/dictionary.cfg` 5165-5178.
- **Running joke [U]:** hints, "subtle but obvious", that the system was made for kerbals, and by someone (pokes fun at the principle of mediocrity); Hitchhiker's Guide reference: fjords on Kerbin.
  [P] deadpan science reports deny it; natural runway on Laythe, bench on Duna's summit, Mohole = globe's axle hole, blank patch on Eeloo; An earlier civilisation: dropped.
- **References [U, rule]: one per franchise.** Hitchhiker's Guide = one tiny stretch of fjords on Kerbin's equator, where they can't form; the rest of Kerbin must make sense.
  The Expanse = Eve's Eros-shaped rock (so never tie the Dres wormhole to it).
- **Real-life references [U]:** no strict limit per world; mixed difficulty, so "almost nobody gets all of them, but there's something most people get".
  Decided: tiny biome "Cornfield" on Kerbin (Cornfield Bomber, 1970; aircraft parts in the surface sample); Mars Climate Orbiter's unit mix-up on Duna; golf on the Mun (form open).
  Rejected: Lowell's canals, Pluto's heart (too obvious), a 4.45x crater pair (too obscure), the "hole in one" crater on Duna (golf is the Mun's).
  [P] must work as terrain or a plain joke if missed; at most one obvious per world; spread out. The other proposals are in the doc. History is from memory: check before writing game text.
  Biome size limit: one pixel of a 4096-wide map is 2.3 km on Kerbin.
- **Kerbin** [U] a bit greener than Earth, must please others too. [P] keep the continents, KSC's coast, crater bay; better coasts and mountains.
- **Moho** [U] the Mohole is what people remember. Live TPR map has only a dent about 40 km wide at the north pole. [P] shaft 5 km wide, 10 km deep; scarps (shrinking squeezes: no open cracks); lava plains; pale pits.
- **Eve** [U] alien paradise, hostile to kerbals; thick primordial sea ("Explodium Sea" in game); half-buried Eros-shaped rock as an Expanse nod; land may be biological if it is dead biomass; not disgusting.
  [P] fossil reefs, shell cliffs, terraced pools; rock 34 x 11 km on its side in Crater Lake; pale lilac stone, purple still dominant. Parallax places plants by altitude, slope, noise; per-biome control unchecked.
- **Duna** [U] "mars, but orange and drowning itself in sand", shield volcanoes. [P] dune seas, one giant volcano (12-15 km: exception to the height rule not yet approved), layered caps, a bit redder.
  Ike does not hang still here: 36,632 s orbit against Duna's 100,559 s day, inclined 30 deg.
- **Dres** [U] equatorial ridge; halves may differ but not starkly; must still feel like Dres. [P] charcoal everywhere, pale marbled rock, bright-rimmed craters kept, giant south basin, smoother north.
  [U] hidden wormhole that throws ships into an odd orbit, met by accident. [P] invisible 20 km zone over the equator, open about 2 % of the time, active ship only, no fast warp or burn, once per ship, survivable exits, off switch. Needs plugin code.
- **Bop** [P] the Kraken's moon: coiled grooves, pit rows, playful. Dead Kraken's presence in the live game unchecked.
- **Pol** [P] pollen joke (game text: sharp everywhere, unexplained spires, jagged structures inside): spires are tips of crystals running through the moon.
