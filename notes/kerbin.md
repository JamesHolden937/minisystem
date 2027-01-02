# The procedural Kerbin

Started 2026-12-24. **Since 2026-12-25 there is one seamless Kerbin: `data/kerbin/biomes.npz` (final, chosen by the user) and `data/kerbin/height16k.r16`, offline. Nothing of it is in the game yet.** [U] = user's words or decision,
[P] = Claude's proposal, not judged yet. Rules for every body: `procPlanets.md`. Fine noise: `erosionNoise.md`.
**Two lines that say what Kerbin is [U]:** "kerbin is kind of like a nursery in the game", and "earth, but more green, perfect, and no big cities".

## Decisions [U, 2026-12-24]
- "keep things simple and innocent, kerbin is kind of like a nursery in the game".
- "mountains should be sized like real mountains".
- "I don't think we should calm the planet too much, I think material and greenery give the nursury feel. it is a game, and flat reads as boring, not peaceful". So: innocent through colour, plants and
  ground materials, not through flat land.
- "keep stock's biome layout, but overhaul all the biomes" (loosened on 2026-12-25, below).
- "I think blending biomes better than stock would be nice". The user also asked whether there should be snow; decided by the climate, below.
- "kerbin is super important to get right. it should be an absolutely stunning gorgeous home, yet feel a bit to simple for our grand ambitions. and make it recognizably stock kerbin".
- Coast: "we have an entire planet so we should do all sorts of coastline. straight coastlines, fjords, weird gulf of mexico strip of islands thing, and other things". Then: "we have thouosands of kilos of
  coastline, don't cram it all here. do what makes sense here". So: one kind per long stretch, each where stock's map already hints at it; the space center keeps a plain coast.
- "how do we make kerbin feel beautiful but just not enough?" Claude proposed taming it; the user chose instead to make Laythe really alien (`worlds.md`, Principles). So nothing here gets toned down for
  contrast; the 400 m cliffs stay. Only the ring islands should go: stock Laythe is made of them (`worlds.md`) [P].
- **Trees [2026-12-25]:** "I think we can make do with what we have now. too much might start feeling too earthy." So: no new tree models and no asset packs; the climate only decides where Parallax's own four stand (next section).
- Distant woods: "trees merge into a canopy further out, maybe you could raise the ground and use a procedural texture?" Prototyped, see "Canopy".
- Earlier: a bit greener than Earth, must please others too; tiny biome "Cornfield"; one stretch of fjords on the equator (`worlds.md`).

- Placing [2026-12-25]: "we probably shouldn't be hand placing anything, except for the stock height map and biome map as reference. Everything else should be logically generated." Exception kept because the user
  asked for it: one tiny stretch of fjords on the equator (not built).
- "Let's work on kerbin first" (before Laythe).
- "make sure all rules use our land." and "we should mostly use the climate to place features within biomes" (2026-12-25): the biome says how open and rugged a place is, the climate what grows there. The first is done, the second only for woods, dry
  grass, tree line and snow.
- **Biomes may move** (2026-12-25): "would it be a huge deal if we moved the biomes, as long as distribution feels mostly the same? ... we've got to preserve shape though. it's got to be kerbin." Of three maps the user chose the one where climate
  alone decides: "number 2 is good enough, honestly. it looks pretty nice to me. why don't you save that as the final version, along with the heightmap?" See "The final biome map".

- Climate [2026-12-25]: "snow needs humidity too. Also you could place trees based on air density and humidity. you could probably simulate humidity yourself."

## Make Kerbin: `tools/kerbin/make.sh` (7 min)
Order: `climate.py` and `rivers.py` in turn twice (rain shapes the land, the land shapes the rain), `waves.py`, `planet.py` (coast and mountain rules), `whole.py all`, `checkWhole.py`. Then `region.py [places]` cuts squares out of the planet for
`view.py` and `check.py`.
- **One land.** `rivers.py` makes the planet-wide ground on a 4.6 km grid; every rule reads it (`ours()` in `planet.py`), and `whole.py` builds the detail to stand as high (agreement 0.99, height ratio 1.03). Until 2026-12-25 rules read stock's heights (agreement with
  our own ground 0.29) and every square had its own ground: cliffs stood where our land was flat. Stock's heights are used for the coastline, for its great river, and as the starting shape before erosion, so that the great divides stay.
- **One chance.** `chance.py`: noise that belongs to the place on the globe, the same in every square and on every grid.

## The final biome map: `data/kerbin/biomes.npz`, `.png` (frozen, 2026-12-25)
- 4096 x 2048, the format of `stockBiomes.py`. Stays where stock has it: Water, Shores, Highlands, Mountains, polar ice. Moved: Deserts (the driest land, now at 15 to 40 deg, mostly west coasts), Badlands (dry and rough), Tundra (coldest),
  each at its stock share of the globe within 0.1 %; Grasslands are the rest. 85 % of the land keeps its biome. `moveBiomes.py` froze it from the trial and refuses to run again.
- Differs from the picture the user chose only in a few specks of tundra on the equator, which came from mountains 10 km high; they are grassland now.
- Nothing in the game hangs on places: science goes by biome name, TPR removes the desert launch site, the live save has no surface science from Kerbin (checked 2026-12-25). **Still to do for the game:** Water and Shores must follow our coast.

## The height map: `tools/kerbin/whole.{py,cpp}` (2026-12-25)
- `data/kerbin/height16k.r16`: 16384 x 8192, 576 m a pixel at the equator, unsigned 16 bit little endian, row 0 = north, column 0 = longitude -180, metres = value x 0.17 - 5000. 268 MB, not in git: `make.sh` makes it again. In git: `height4k.png`,
  the same at a quarter.
- **How:** a first erosion with stock's plain coast tells where valleys run; 115 overlapping squares get the shores of the rules (`region.py`, `shores.py`), each place from the nearest square, blended over 40 km; then the whole planet erodes in one
  piece on three grids up to the full size; last come valley floors, beaches, cliffs, the sea floor, the ice domes and the space center's level ground.
- **Rain hardly flattens land** (`WET`): with its full effect the jungle belt was a plain and the deserts the roughest land.
- **The sea floor is ours**, not stock's: shallows as wide as sand, land height and chance make them (`shelf` in `planet.py`), narrow round small islands, deepening without a rim.
- **Checks:** `checkWhole.py` reads the saved file: Kerbin's shape, heights by biome, high ground in the mountain biome, rivers, seams, space center.
- **Result:** 98.6 % of the globe agrees with stock on land or sea; -4600 to 5429 m. Median and 99 % height, m: Grasslands 404, 1399; Highlands 650, 2133; Mountains 1373, 3900; Deserts 338, 1103; Badlands 582, 2068; Tundra 218, 1163.
  96 % of the land above 3 km is mountain biome. The space center's level ground reaches 2.4 km, the nearest water is 5.6 km away (moved since, see "The space center, 4 km further east"), a strip island and lagoon lie in front of it, mountains stand on the horizon.
- Pictures: `logs/procKerbin/{planet,globes,map,arrival,sheet,shoreMaps,riverMaps}.png`. Intermediate maps in `logs/procKerbin/whole/` (7 GB) are needed by `region.py`; `make.sh` makes them again.
- **Weak spots:** only one kind of mountain so far; at 60 to 70 deg fjords are fewer than on Earth's best coasts; a few rivers end in small lakes; hills of 170 to 260 m stand 5 to 15 km from the space center where rivers are turned aside.

## Climate: `tools/kerbin/climate.py` (2026-12-25) [U: the idea; P: the rules]
```
.venv/bin/python tools/kerbin/climate.py         # 10 s: climate.npz (rain, humidity, snow line, tree line, woods; 9 km a pixel), climate.png. Before planet.py and view.py, which read it
.venv/bin/python tools/kerbin/climate.py earth   # the same simulation on the real Earth, against measured rain at 52 places
.venv/bin/python tools/kerbin/climate.py tune    # looks for better knobs, on Earth only (SEED, GRID, ROUNDS)
```
- **Simulation:** water evaporates from the sea (and from land that got rain), winds carry it, it falls where air is nearly full, where it climbs, where winds meet. Winds from Kerbin's size and day: trade winds to 34 deg,
  westerlies to 65, highs over the oceans that make west coasts dry and east coasts wet. No tilt, so the rain belt stays at the equator (it wanders up to 9 deg with the weather [P]).
- **Tested on Earth**, where it was tuned: Sahara, Namib, Atacama, Gobi, Amazon come out in place. Single places are off by a typical factor of 3.2, half of them within a factor of 2, rank agreement 0.71 (a guess from latitude alone,
  fitted to the same places: 3.8, 38 %). Worst: India, whose rain comes from seasons, which Kerbin lacks. Trust the pattern, not a number. The measured values are from memory, rounded.
- **Kerbin:** wet belt within some 8 deg of the equator (the space center is in it), dry from 15 to 40 deg, wet again from 45 to 65 deg.
- **Biomes and climate** now mostly agree, since the biomes moved. Rain is still held inside what a biome needs to look as it does (`RANGE`), mostly a floor of 500 mm for grassland (43 % of the land unchanged, 51 % raised, 6 % lowered): Kerbin is greener than Earth. The moved deserts are drier than 94 %, the badlands than 88 % of the other land within 25 deg of the equator.
- The rain belt's middle wanders by several degrees from meridian to meridian (`lean`), or its edges run through the continents like ruler lines.
- **Snow** lies where more falls than melts (4 mm a day per degree, counting the warm hours of each day). So wet mountains are white lower down: at the equator from 3.6 km in the wettest tenth, 4.1 in the driest; 30 deg 2.9 and 3.2;
  60 deg 1.5 and 1.9. 10 % of the land. West of the space center from 3.6 km. Stock's ice biomes are ice whatever the rain.
- **Trees** need rain against evaporation (none under 0.3 of it, closed woods from 1.0; Holdridge's life zones), a daily mean above 5.5 C, and air of 0.67 to 0.80 kg/m3 (none to full; Earth's highest trees and closed woods). On Kerbin
  the cold ends them first at every latitude (3.3 km at the equator, 1.9 at 30 deg, 0.5 at 60); thin air only thins the woods above 2.9 km near the equator. Woods could cover 42 % of the land.
- In the viewer: closed woods where wet, lighter grass with single trees where dry, no hard border.

## What stands where: `tools/kerbin/{air,waves,planet}.py` (2026-12-25) [P: every rule]
**Water is what lies below sea level in stock's height map, not what its biome map paints as Water** (`load()` in `planet.py`):
stock paints its shallows, 4.5 % of the globe, as Shores.
```
.venv/bin/python tools/kerbin/air.py        # the thermometer: temperature, tree line, snow line by latitude
.venv/bin/python tools/kerbin/planet.py     # 5 s: planet.npz (kind of coast and of mountain for every pixel, ridge direction, rivers), planet{Coast,Mountains}.png. After climate.py
python3 tools/farm/airTemp.py [check]       # 1 min: reads the curves out of the game again -> data/live/airTemp.txt; check: is our milder curve in the game as designed
```
**Temperature.** The game's own curves; no tilt, so no seasons: the daily mean is the whole climate.
- As the game had it: 36.5 C at the equator's sea level, freezing at 3.9 km there; at sea level it froze at 45 deg already, -11 C at 60 deg, while stock is green to 70 deg: all land between 45 and 70 deg would be white.
- **Milder middle latitudes, in the game** [U, 2026-12-25: "sure, we could mild out the middle latitudes"]: `GameData/MiniSystem/MiniSystemAir.cfg`, written by `air.py cfg`; the same up to 30 deg and at the pole, 0 C at sea level
  at 72 deg. Air there is up to 7.6 % thinner (at 55 deg). Checked on mini0 (`airTemp.py check`): within 0.1 K of the design, no other curve of any body changed. Installed in the live game; not flown. Undo: delete the file.

**Coast: three questions, two overrules.** How high is the land behind (mean height of our own land within 30 km, as a rank among all coasts), how high are the waves (`waves.py`, m), how much sand do the rivers bring (sediment of all rivers per km of
shore, spread 60 km along by the waves; rank). All averaged along the shore; a kind then holds for a stretch.

| | waves under some 0.45 m | higher waves |
|---|---|---|
| low land, **or plenty of sand** (upper quarter or so; it also makes the shallows wide) | quiet gentle shore | shallow water: strip islands; deep: long straight beach |
| hills, little sand | drowned river valleys | coves and headlands |
| high land, little sand | drowned river valleys | cliffs |

- **Why sand** [U, 2026-12-25, about cliffs at the space center: "seems quite out of place. wouldn't strip islands feel better?"]: without it the rule put cliffs there, because stock's land behind is high (our own is not). And that coast gets more river sand
  than 94 % of all (4000 mm of rain, mountains 100 km behind), and sand in front of a coast keeps the waves off the rock. Like Guatemala's Pacific coast. Only the steepest few per cent of coasts stay rock in spite of sand.
- Overruled by stock's ice (ice front), by a river of more than 15 km3 a year (simulated rain less evaporation) into sheltered water (delta), and by cold (ice reached the sea in an ice age 10 K colder: beyond about 60 deg):
  hills become fjords, low land a thousand islands.
- **Waves** (`waves.py`): from every shore point 36 rays run out over open water; along each the simulated wind that blows towards the shore raises waves by the usual growth law, far swell runs on and fades. Set on the real Earth:
  35 coasts, typical error 0.40 m, correlation 0.84 (known values from memory, rounded). Kerbin: half its coasts under 0.43 m, highest 1.6; its seas are small. All coasts of Earth simulated the same way: 0.65.
- **Look at the finished ground, not only the 576 m map** (`check.py` does now): cliff walls had lifted all land behind them, the space center to 120 m behind a 146 m rim, and no overview picture showed it.
- Shares of the shore: `planet.py` prints them (drowned valleys 18 %, quiet 17, strip islands 14, coves 11, straight 10, cliffs 8, ice front 8, low islands 6, fjords 4, deltas 4).
- **In the ground:** every kind of shore that the rules put near a place is worked out by `shores.py`, then blended by nearest shore over 11 km (`rules()` in `region.py`). Cliffs grow with the land behind, 40 to 400 m. Deltas: one rounded fan per
  great river, sized by its water. Drowned valleys and fjords: long and wide where a large river comes down, short and narrow at small ones; none in the polar ice. Samples stand where a kind is purest on a mainland.
- **The space center** [U, 2026-12-25: "what happens if you don't hand shape space center coast, I'm fine with that"]: nothing of its shore is shaped by hand any more. By rule: strip islands
  and lagoons in front of it and in stretches along the whole coast north and south, long beaches between; a river winds into the lagoon some 30 km north. Forced: level ground at 64 m within 2.4 km, fading out by 6.5; and stock's shore is
  moved out there **before** the coast is built (`move` in `region.py`), by 17.5 km, so that it ends up 5.6 km off and the lagoon forms in front of it; moved afterwards, it filled the lagoon in.
  Two of stock's small islands (one with the old airfield) are put back because the smoothing would lose them; islands under 1500 km2 keep their own shape everywhere, or the strip recipe lays bars round them.
- **In the live game the space center stands on a flat square of about 15 km, a peninsula** (measured on mini0, `tools/farm/kscGround.py`, `logs/procKerbin/spaceCenterShore.png`): the game stamps a height picture there (`MapDecalTangent`
  "KSC", radius 7500, in TPR's `03_Kerbin.cfg`), on top of a small boxy cape in stock's own map. **When our Kerbin goes into the game that stamp must go or shrink**, or the square comes back.

**Rivers: one network for the whole planet** (`tools/kerbin/rivers.{py,cpp}`, 2026-12-25; 30 s) [U: "yes, but your rivers look very straight and geometric right now", to more rivers than stock, stock's kept]
- **Which places are rivers:** runoff (simulated rain less evaporation) runs over land that keeps rising by biome, and the water wears it down until valleys stand (stream power, 2048 x 1024). Traced from 4 km3 a year up: 250 reach the sea,
  64 of them with over 15 km3; 76,000 km in all. A swell of hard rock turns rivers away from the space center: none within 25 km.
- **Stock's great river** in the northwest (over 1000 km, 40 N, 155 to 136 W) stays: its channel starts at sea level, so the water finds it; 92 % of stock's long river length has ours within 9 km. The "river" in the southeast (28 S, 78 E) is a
  chain of long lakes in stock's height map and stays that.
- **Water only at sea level** (KSP): rivers under 8 km3 a year hold none; from 22 km3 they are cut down as far up as they would run under 34 m. 14,000 km hold water, 2900 of it stock's. Above that the bed is a green valley floor.
- **Shape:** traced cells are smoothed, moved by noise that depends on the place only (so junctions stay joined), and given meanders of about 11 widths where the ground is flat. Directions within 3 deg of the grid's eight: 13 %, as chance
  gives. Length against the straight line over 50 km: 1.5 (Earth's mostly 1.1 to 2). Half width 0.42 to 1.1 km: a bit over real, a 576 m pixel cannot hold less.
- **In the ground** (`streams()` in `region.py`): rivers with water are arms of the sea with green banks, and wind on to our shore where it lies further out than stock's; above, the eroded land drains into the given bed. `check.py`: unbroken from pixel to pixel.
- **Sand** is now sediment: `mud()`, Syvitski and Milliman's formula (water, basin, height, warmth). On 18 real rivers its spread is a factor 3.7, water alone 4.7 (without the Yellow river 3.1 and 3.7); absolute values about 2 times too high,
  only the ranks are used. The space center's coast: top 10 %.
- Loops whose neck is under two river widths are cut off, as rivers do (`unring`), and a river that touches the one it joins ends there: no ring is left anywhere.
- To do: rivers end bluntly where their water begins; a painted stream bed above that would hide it.

**Mountains: origin x carving.** Origin gives the plan (which way ridges run, where the steep side is), climate gives the shapes cut into it.
- Origin, one per range (102 ranges of stock's mountain biome), from its shape and its distance to water: under 3500 km2: lone mountain; within 150 km of a gulf or strait: tilted blocks, steep towards the water (a young
  rift); within 260 km of the open sea and longish: coast range with volcanoes in a row; long and inland: folded ranges, parallel ridges; else a high massif. Highlands with no range near: old worn hills. Deserts and
  badlands: table mountains and canyons. Share of the high and dry land: blocks 24 %, worn 21, folds 17, tables 16, volcanoes 8, massifs 7, lone 7.
- Carving [P, not built]: above the ice age's snow line (2.9 km at the equator, 1.4 at 30 deg, 0.7 at 50, the sea at 60) sharp peaks, round-headed bowls, wide U valleys; below it rivers cut V valleys; dry land keeps bare steps.
- Limits: stock's ranges are mostly stubby (median 1.8 times as long as wide), so the origins are a reading of its shapes, not a reconstruction of real plates. Thresholds chosen so that no kind takes over.
- **Not built yet:** the ground still has one kind of mountain everywhere.

## What is there now
- Relief, rms m by feature width (`tools/earthCheck.py ref`):

  | | <12 km | <24 | <48 | <96 | <192 |
  |---|---|---|---|---|---|
  | real Earth, all land | 49 | 40 | 50 | 61 | 82 |
  | real Earth, most mountainous tenth | 113 | 92 | 111 | 131 | 181 |
  | live game, all land | 172 | 160 | 180 | 173 | 163 |
  | live game, most mountainous tenth | 262 | 224 | 243 | 226 | 216 |
  | stock x2.5, all land | 184 | 175 | 256 | 328 | 413 |

  **The live Kerbin's ordinary land is rougher than Earth's most mountainous tenth up to 96 km width: it has no plains.** Its mountains are 1.7 to 2.4 times Earth's at those widths.
- Stock's biomes (`tools/stockBiomes.py kerbin`), share of the globe: Water 47.4 %, Grasslands 25.2, Highlands 9.9, Shores 5.3, Mountains 4.1, Deserts 2.4, Southern Ice Shelf 1.8, Badlands 1.2,
  Ice Caps 1.0, Northern Ice Shelf 1.0, Tundra 0.6.
- Mountain biome: 84 % of its area lies in 40 patches over 5000 km2, the largest 80,000 km2 and up to 60-120 km wide at x2.5. That is room for real ranges of many real-size peaks, not for one stretched one.
- **Within 300 km of the space center:** water 49 %, grasslands 24, highlands 17, shores 6, mountains 4 (nearest 91 km, to the west); a desert starts at 289 km. Badlands, tundra and ice are 1800 km or more away.
- Live game: the space center stands among flooded islets; in stock it is on a plain, unbroken coast. `logs/procKerbin/ksc_align.png` (stock height, stock colour, stock biomes, live height).

## What grows in Parallax (its `Configs/Kerbin.cfg`, live game, 2026-12-25)
- Trees, one model each: **oak** and **pine** (Grasslands, Highlands, Mountains, Shores; 52-2000 m and 140-4000 m), **palm** (Shores, 30-45 m only), **baobab** (Deserts, Badlands; 50-2000 m). Also cacti in five sizes and three clusters, a shrub, a fern, daisies,
  roses, grass. Tundra and ice: nothing.
- GPU memory (from Parallax's source and the texture files of its version 1.0.1, not measured in game): a texture file is loaded once per planet however many scatters name it; a tree's textures are 10 to 27 MB, all of Kerbin's scatters 210 MB; a second scatter with
  the same files costs only its buffers, 64 bytes per drawable object: 3 MB at stock's limits, 15 MB at a dense forest's.

## Dense forests in Parallax: yes, with other settings than stock's (measured in game, 2026-12-24)
User: "I like the dense forests, but can parallax handle them?" `tools/farm/forestTest.py` + `ForestTest.cs` on kscale1; highland at 3, -80; closed forest in every direction, on the live game's present ground.
- Median frame, ms, uncapped, no UI, each run twice (they agree to 0.4), at 2880x1620 with `SUPERSAMPLING` 67 (about 1080p inside, as the live game: 4K output, 50 %, DLSS):

  | | no trees | closed forest, stock's distance steps | closed forest, flat trees from 800 m |
  |---|---|---|---|
  | camera 145 m above the ground | 9.2 | 23.1 | 14.6 |
  | flying 400 m up at 157 m/s | 9.2 | - | 12.3 to 12.8 |

  60 Hz allows 16.7. In flight one single frame of 41 ms (26 without trees). At 1440x810: 4.7, 17.5, 9.5 (8.3 with trees to 7 km instead of 10.5).
- **What costs:** about 0.35 ms per 1000 trees of the middle step (an oak has 900 triangles, stock draws them so to 2.45 km), 0.03 ms per 1000 flat ones. Keep the middle step short.
- About 2400 trees per km2 close the canopy (Parallax's trees are far bigger than the viewer's, which needs 8300); stock has about 1100 trees in view, a closed forest 210,000.
- Needed in the scatter config: `populationMultiplier` about 30 for oak and pine, `maxRenderableObjects` of the last step 120,000 and up (stock 26,000 and 9000: more are not drawn), last step from 800 m, full detail to 120 m.
- Parallax keeps the distance steps as fractions of `range` in memory (metres in the config). kscale1's `k_*.sfs` craft is a launch clamp and cannot fly.
- **Not tested:** real 4K output, a big craft beside it, woods in patches placed where the ground is painted as wood (Parallax places by its own noise, height, slope and biome), beyond 10.5 km (ground colour must take over).

## Traps
- **The game's map files are mirrored:** longitude = 90 - 360 x (checked with seven launch sites). `stockBiomes.py` turns them round; `stockMaps.py` and `renderBody.py`'s `current` do not, so their Kerbin is
  mirrored and the space center seems to lie in the sea.
- KSP has water only at sea level: a river above it is a dry valley. TPR adds two biomes of its own (The Cold Ocean, Cold Shores); icebergs grow there.

## Style [P]
Rules: one plain idea per biome; lush and bright; hills nearly everywhere, round in the lowlands, sharp in mountains and badlands; from any spot something on the skyline to go to; a few big rivers wide and low
enough to hold real water. Mountains 1.2 to 1.6 times Earth's relief at their width; ordinary land about as rough as
Scotland or rougher (numbers below), so mountains still stand out. Flat only where it is meant
to be: the space center, beaches, river plains.

| Biome | Idea |
|---|---|
| Grasslands | lively green hills, meadows with patches of wood, flowers |
| Highlands | round green hills, broad valleys |
| Mountains | few, clear ranges with snowy tops, green valleys between |
| Shores | long pale beaches, lagoons, now and then white cliffs |
| Water | pale turquoise shallows, then deep blue |
| Deserts | golden dunes, a few table mountains |
| Badlands | striped red canyons |
| Tundra | low hills, ponds, autumn colours |
| Ice caps, ice shelves | smooth white dome; flat shelf that ends in a cliff, icebergs |

## Looking at it: `view.py`, `ground.cpp`
```
.venv/bin/python tools/kerbin/region.py [places]    # cuts the home region or a sample out of the planet
.venv/bin/python tools/kerbin/view.py [name]        # map, views, sheet; `shores [names]`: the samples
.venv/bin/python tools/kerbin/check.py              # the home region: space center, coast, biomes, relief
```
- `ground.cpp` adds the fine recipes of `tools/erosion/biomes.h` below the map's 576 m: what a terrain plugin must do per vertex.
- **With and without them** (`fineNoise.py`, 45 s -> `logs/procKerbin/fine{Tops,Views}.png`; a typical spot of each biome, picked by rule). Added, rms m: Mountains 77, Badlands 33, Deserts 32, Highlands 23, Grasslands 21, Tundra 14, Shores 6, Ice Caps 5.
  At 38 m between vertices (mesh level 12) gullies, dunes and benches are there; at 153 m (level 10, today's Kerbin) small gullies and dune crests blur and the badlands' benches turn into soft lumps: **our Kerbin needs level 12.**
  Weak: badlands look like sand with scattered pits, not striped red canyons; under closed woods the recipes hardly show.
- **The water's edge is placed inside the pixels** (from the smooth distance field); from the 576 m pixels alone every straight beach came out as waves of 1 to 2 km.
- **Colours** (`view.py`, 2026-12-24): moved towards stock's from orbit: deeper greens, olive brown uplands, navy sea with a pale rim, muted sand. Medians on the lit map, before -> now (stock's raw, unlit map): meadows
  122 172 61 -> 93 148 58 (57 70 46), highlands 95 134 64 -> 78 119 62 (54 57 41), desert 228 210 153 -> 221 203 153 (109 101 74), deep sea 26 72 122 -> 24 51 94 (13 26 41). Still livelier than stock on purpose.
  Side by side: `logs/procKerbin/stock_ours.png`.
- **Blending of materials** (`view.py`), never a cross-fade of two colours: plants of one biome reach into the next in patches (heather on tops, meadow in hollows). How dry a place is (`dry` in `region.npz`,
  0 to 1) is a field of its own: meadow, then straw with single trees, then sand between tussocks, then dunes; the shore strip is as dry as the land behind it.
- **Height belts in the mountains:** woods to about 1.75 km, meadows, more and more bare rock from 1.9 to 3 km, snow (heights: "What stands where"; the belts were 1.75, 1.9 to 3 and 2.9 km until 2026-12-25), lower in gullies, in patches at its
  edge. Slope: snow thins from about 45 deg and is gone by about 55.
- **What made it work:** a fixed random factor on each flow direction (else valleys run ruler-straight along the grid's diagonals); slope falling with drained area^0.58, not 0.5 (keeps the inland low while the
  hills stay lively); a mountain biome at 3 to 5 times the uplift of its surroundings, or the highest peaks end up in the highlands.
- **Weak spots:** the first 10 km behind the coast are quite level; trees, flowers and colours exist only in the viewer; the desert's dunes are faint.

## Coast kinds as shapes: `tools/kerbin/shores.py`
```
.venv/bin/python tools/kerbin/region.py fjords barrier ..   # 460 km squares where the rules make that kind purest -> logs/procKerbin/sites/<name>/region.npz 
.venv/bin/python tools/kerbin/view.py shores [names]        # 40 s: shoreMaps.png, shoreViews.png
```
- Each kind is a function of the distance to stock's shore; fjords and drowned valleys first run a quick erosion, then let the sea fill the rivers' valleys. Snow, needle trees and the tree line follow the air temperature.
- Weak: the pictures' cameras are placed automatically, so coves and strip islands look duller there than they are; delta arms are at least 1 km wide (map pixels).
- Cliffs: a 576 m map cannot hold a wall. `ground.cpp` builds it from the wall's height and the distance to the shore, and lowers the map's own ramp in front of it. **In the game the terrain plugin must do the same.**
- **Tall cliffs lean back** [U, 2026-12-25: "the cliffs look unnaturally sharp ... if this is actually realistic, feel free to keep it like this"]. Real ones up to some 200 m do stand sheer with grass to the edge (Moher, 214 m), so walls to 160 m are as before
  (face 70 to 74 deg). But every wall was 56 m deep however high: 80 deg at 200 to 300 m, 84 above. Real cliffs that high fall in slabs and gullies. Now each metre over 160 adds a metre of depth, and deeper notches (`lean()` in `kerbinMap.h` and `ground.cpp`, keep them alike): 67 deg.
  11 % of the cliff shore is over 200 m. Picture: `logs/kerbinGame/differ/cliff/sheet.png`, top. The orbit map was not made again (nothing to see from there).

## Canopy: woods in the distance (2026-12-24) [user's idea]
- Single trees to 3 km, beyond that one raised skin over the treetops. First tried in the viewer (`shell()` in `view.py`, `logs/procKerbin/canopy.png`); the one in the game is below.

## In the game: `tools/kerbin/game/` (2026-12-25)
```
tools/kerbin/game/export.py [map] [biomes] [orbit] [cfg]   # height16k + biomes -> GameData/MiniSystem/PluginData/Kerbin/ and MiniSystemKerbin.cfg (written by config.py)
tools/kerbin/game/build.sh                                 # the plugins; OUT=dir builds elsewhere
tools/kerbin/game/testDll.py                               # the game's DLL against the offline tool, under Wine
tools/farm/kerbinTour.py OUT PLACE.. | globe | time | heights   # pictures, frame times, heights on kscale1
INSTANCE=kscale1 tools/farm/kerbinWest.py build            # the probe for the next two (instance stopped; delete KerbinProbe.dll from its FarmAgent/Plugins afterwards)
tools/farm/kerbinWest.py OUT [KM..]                        # as the user looks at it: 250 m up, every 10 km west of the space center, 8 s a stop
tools/farm/kerbinDlss.py OUT KM NORTH_KM [CASE..]          # the same view with other anti-aliasing, standing or flying
```
- **Ground:** `kerbinMap.h` is the one source of height, colour and plants; `kerbinTool` (offline) and `kerbinGround.dll` (a PQSMod through BurstPQS, `KerbinGround.cs`) both compile it. `Light` scales the ground's colour for the game, `LeafLight` the map's
  wood colour in the canopy.
- **Trees:** Parallax places them by our own plant values, not by its noise and biomes (`KerbinTrees.cs`, Harmony). Densities, distances and tints: `config.py`. `LEAF` is one colour per kind; every one of Parallax's pictures (near leaves, flat
  tree, flat top) is tinted so that its mean gives that colour. Parallax's own tints drift from olive to mustard and from brown to black with distance.
- **Canopy** (`canopy/`): over every terrain quad with wood, 14 layers between the wood's floor and its highest top (7, 3, 1 on coarser quads), each cut to the crowns that reach it. `CanopyMesh.cs` and `Canopy.shader` are used by the game and by the lab.
  - Its pictures are photographs of Parallax's own trees from above, at true size and density: `lab/mu.py`, `lab/lab.sh bake`, `crowns.py`. They come from the user's installed mod: **generated on this machine, never in git** (`PluginData/` is ignored).
  - Kinds and borders: on quads up to 80 m between vertices the very mask that places the trees; coarser ones cannot hold that mask's 95 m patches and get density and share of needle trees, broken up by a noise in the shader.
    That noise is turned by 64ths and a quad's uv starts at a multiple of 64, or it would jump at every quad border.
  - It is complete at 2.75 km, before the trees thin out (2.64 to 3.3 km). From 5 to 25 km it drifts to the map's wood colour, which is what orbit shows.
- **The lab** (`canopy/lab/`): the same Unity as the game's (2019.4.18f1), Parallax's meshes, textures, three distance steps and lighting rules on a piece of our Kerbin; each view with single trees all the way (the target) and with the canopy.
  `lab.sh shoot broad:0:0:2200:300:25:60`, then `compare.py` with the same views. About 20 s for four views, against minutes in the game.
  - Mean colour mostly within 5 to 10 % of the single trees, worst 16 % (far oak woods against the light). Known differences: small groups of needle trees in oak woods fade out far away.
- **Seen before the rebuild** (user: "it doesn't look too great right now, doesn't match up with the trees well"): crowns painted by hand at half the trees' size and height, borders and colours of their own.

### Greens, woods, flight blur (2026-12-25, after the user's first flight)
- **Greens** are set against stock's grass, by the mesh's vertex colours (`KerbinProbe.colour`): stock r/g .81, b/g .60; ours was .66 and .38 (too little red and blue), now .78 and .58. The blades had Parallax's yellow tint on top: `BLADES` in `config.py`.
- **Yellow, grey and pink spots** in the meadows were painted flower drifts, 100 m wide: from the air they read as stains. Gone; heather is a hint (.07).
- **Woods** are groves with glades (`GLADE`, `FEWER`, `SOFT` in `kerbinMap.h`): 46 % of the land within 380 km west of the space center (was 65), 16 % of all land (was 26). `DENSITY` 1300 trees/km2 (was 2400); `lab.sh bake` with `LAB_DENSITY` (printed by `config.py`) must follow it.
- **Trees smeared by DLSS in flight** (`tools/planetMotion/`): above 5 m/s KSP holds the craft still and moves the planet. Terrain tiles report that motion, but Parallax's trees (`DrawMeshInstancedIndirect`) report none, so DLSS and TAA took them for standing
  still. `MiniSystemPlanetMotion.dll` writes the motion of everything solid, except inside a box round each craft, from the depth and the planet's movement. Not only Kerbin: every body with scatters.
  - Proof: `KerbinProbe.grab` reads the motion DLSS is given. Off: 31 % of the right half (the wood) at zero while the ground beside it moves. On: ground within .07 px of Unity's own, trees with it. Four photos each at 200 m/s: near trees 8.0 -> 11.2, middle 6.3 -> 7.5 in fine contrast.
- **Leaf tint per land** (2027-01-01, strength 1.0 = B installed as recommended, the user has not judged it; user: far trees "look unnaturally green", vary with biome): `SHADER..B` in `kerbinMap.h` (biome weights, dryness, warmth, wet, height, groves), at `TREE_TINT` / `CanopyMesh.Strength`.
  Near trees take it through Parallax's `coloredByTerrain` with our own colour buffer (`KerbinTrees.cs`, `Tinted`), canopy by UV2, the painted wood in the mesh colour. `KerbinProbe.tint s=` changes it live (ground: after a reload).
  The orbit map was re-exported with the install (colours not yet looked at). `Values` went 12 -> 15: `MiniSystemGround.dll` must be rebuilt with the kerbin DLLs, or the ground gets stripes.

### Woods that vanished on approach (2026-12-25)
- User, flying at about 400 m/s: "some of the canopy trees just disappear as I got close". **Not speed**: standing still a quarter of the wooded tiles near the camera held no trees either.
- Parallax's own noise still ran after our map had spoken: `cutoffScale` .9 left out five trees of six, and all of them on many tiles. The canopy shows every wood of the map, so those woods ended where it gives way (2.2 to 2.75 km).
  Now 0 for oak and pine (`CANOPY` in `config.py`). It still thins palms and baobabs, which have no canopy; their numbers in `TREES` were set by eye with it.
- With the noise gone the density formula showed its error (1604 trees/km2 for 1300): area of a finest quad and triangles per quad corrected. Measured now: 85 % of 1300 x the wood's share of each tile, sizes as the lab draws them.
- Proof: `tools/farm/kerbinHoles.py`, tiles with wood but no trees nearer than 2.2 km, in 8 s of flight before and 6 s after: 200 m/s 1546 of 8792 -> 0 of 6033, 400 m/s 4084 of 11816 -> 0 of 8652, 480 m/s 4724 of 11441 -> 0 of 9081, 700 m/s 5553 of 9093 -> 0 of 7608;
  0 up to 2.75 km too, at 400 m/s. Slowest frame 17 ms before and after (1600x900, 60 fps cap). `KerbinProbe.stand` counts trees against the map.
- BurstPQS has a speed limit of its own (above 500 m/s no new finest quads, and Parallax puts our trees on no others). Confirmed later, see "Faster ground", last point.

### Grey ground between crowns, canopy on rock (2026-12-25)
- User, from 4 km straight down: "why is the in between ground grey?"; "your canopy will draw trees on rocks ... parallax just says nope". Three causes:
- **Painted floor:** the canopy's lowest layer was solid, in the pictures' dark filler colour. Since the woods were thinned, 44 % of an oak wood and 59 % of a needle wood is gap. Now the lowest layer is cut too (`Floor` .06 in `CanopyMesh.cs`): gaps show the real ground. Filler `mean * .9` (was .6), because far mip levels blend it in.
- **Sky reflection:** the canopy used Unity's Standard shading, whose fixed 4 % reflection of a blue sky is more than dark needles have of their own: teal crowns. Parallax's trees have none; now neither (`StandardSpecular`, 0). The lab cannot show this: it has no such sky.
- **Slope:** Parallax drops trees where it paints rock (`_SteepPower 8`, `_SteepContrast 4.5`, `_SteepMidpoint .731`: thinning from 14 deg, none from 21). Our map allowed woods up to 32 to 40 deg. `soil()` in `kerbinMap.h` now holds that rule for trees, canopy, ground tint and orbit map, and Parallax's own is off for oak and pine (`steepPower = 0`).
  - `b.slope` was not good enough for it (20 % of ground at 21 to 31 deg stayed wooded): the recipes' own gradient ignores how a gully bends as it branches (see "Faster ground"). `steepness()` measures the finished ground from three more heights 38 m round each point, the same on every mesh level.
  - Wooded share by true slope, before -> after: 0.25-0.32 43 -> 35 %, 0.32-0.39 49 -> 17 %, over 0.39 58 -> 0 %. Woods cover 26 % of the land 12 deg round the equator west of the space center (was 30).
- Proof, same view from 3.3 km, single trees drawn out to 6 km against the canopy (`KerbinProbe.far canopy=0 range=6000`): mean colour 69,85,69 and 67,86,69; darkest fifth 39,61,56 and 39,63,58 (50,68,65 with the reflection). `logs/kerbinGame/rocks/far_sheet.png`.
  400 m/s over the steep woods 135 km west, 39 km north: 0 of 35809 wooded tiles without trees, slowest frame 17 ms. Trees standing against the map there 94 %, among cliffs 77 %.
- Cost: a vertex took about 1450 ns instead of 650 (`testDll.py`), on Burst's worker threads. Cured the same day, next section.

### Faster ground (2026-12-25)
- User: "do the tree only slope calculation. also look through your noise algorithms to see if you could speed them up. or maybe the algorithm could calculate slope directly".
- The real DLL under Wine, one thread, quads with land: 1085 -> **352 ns a vertex** (397 before there was a slope rule); height alone 247 -> 99. `testDll.py`, all mesh levels, 8 threads: 1450 -> 376. Same ground: heights within 9 mm, colour within .0015, 57 of 77,000 tree points differ.
  1. **Slope only where something would grow** (`grow` in `look()`).
  2. **Each noise only where it can change the result** (`Pick`, `layer`): no heather in a desert, no rock noise on a meadow. Needed points are packed together and filled up to a multiple of 8.
  3. **Noise in floats from the middle of the tile** (`At` in `erosionNoise.h`) instead of doubles from the planet's centre: 8 points an instruction, not 4. Same lattice, same terrain. Seams 0.5 mm at levels 12 to 10, 26 mm at level 2, whose points lie 50 km apart.
  4. **Five of the nine biome recipes were not vectorised at all** by clang; now all are. How to check: comment in `build.sh`. Only the Windows target tells: for Linux clang fails on them, so timings of a Linux build mean nothing.
  5. **Map lookup:** some 70 integer divisions a point for wrapping at the map's edge; now only at the edge (`patch`).
- **Slope straight from the noise does not work:** against the true slope its correlation is .88, inside one biome as well. The recipes leave out how a gully's direction changes along it; exact needs second derivatives in every octave, dearer than the extra heights. (An earlier note blamed the blending of biomes: wrong.)
- Two extra heights plus the middle one instead of three: 17 % faster, but .97 against .99 to the mesh, and 5000 tree points move. Not taken.
- The Mun and the offline tools use the old path (`D3`): same machine code as before.
- **Above 500 m/s woods still vanished near the camera** (cured the same day, next section). 700 m/s from a fresh start, old and new DLL alike: 1533 of 10393 wooded tiles nearer than 2.2 km at level 11, without trees. BurstPQS makes no level 12 tiles at that speed.
  The "0 at 700 m/s" above came from tiles left over from slower passes: `kerbinHoles.py` must start fresh (no `KEEP`, that speed alone). 400 m/s was clean from a fresh start.

### Canopy stays where no trees stand (2026-12-25)
- Parallax plants only the finest quads; above 500 m/s BurstPQS makes no new ones. After some 15 s at 640 to 700 m/s **every** wooded tile nearer than 2.2 km is level 11, without trees.
- `Canopy.Trees` (set by `KerbinTrees.cs`, asks Parallax itself) says whether oak or pine stand on a quad. If not, its canopy gets a second material that does not fade out near the camera. When trees are ordered it stays 10 frames more, until the graphics card has placed them. Without `MiniSystemKerbinTrees.dll` the canopy stays everywhere.
- Close up the 14 layers show as steps; at that speed bearable (`logs/kerbinGame/rocks/keep.png`, top 700 m/s, below 300 m/s).
- Proof, from a fresh start: 45 s at 640 to 700 m/s, 0 bare of 18912 wooded tiles (12239 held by canopy); slowed to 300 m/s: all level 12 with trees at the first count, 4 s; 400 m/s: canopy steps in nowhere. `KerbinProbe.cover` counts it as `canopyInstead`.
- `kerbinHoles.py`: changing the speed of a running flight by `hop speed=` can silently do nothing; check `speed=` in the answer.

### Full detail at speed (2026-12-25)
- User, on the canopy close up: "look really bad"; then: "Can't you make burst pqs generate as much terrain as it can handle without stuttering".
- BurstPQS has no budget: it builds every quad it wants within the frame, and guards itself with fixed rules (`GetLinearSpeedLevel`: a level less above 500 m/s and at every doubling; `maxQuadLenghtsPerFrame` .03 of a quad per physics step).
- `KerbinSpeed.cs` (in `MiniSystemKerbinTrees.dll`, Harmony on `BatchPQS.ScheduleSubdivisionTargets`) replaces both on Kerbin in flight: finest quads up to 2900 m/s. If the terrain takes over 5 ms in two frames within a second, the limit sinks by 30 % a time, down to the mod's own 500 m/s; after 3 calm seconds it rises again, a step a second.
- Measured (`tools/farm/fastTerrain.py`, 1600x900, no frame cap, nearly empty probe): terrain .1 ms a frame, worst 2.1. Frame ms median / 99 %, limited -> lifted: 700 m/s 7.3 / 12.7 -> 7.6 / 13.2; 1500 m/s 7.3 / 10.3 -> 8.1 / 14.9; 2200 m/s 7.0 / 8.5 -> 8.2 / 16.2. No wooded quad near the camera without trees at 700, 1000, 1500, 2200.
- Guard tested by a budget of 0: back at the 500 m/s rule, canopy in place of trees; full detail again within 14 s.
- The canopy that stays where no trees stand (above) remains as the fallback.
- Other bodies keep BurstPQS's rule. Parallax can also plant on coarser quads (`minimumSubdivisionLevel`): not needed now.

### Canopy and trees, coarser tiles (2026-12-25)
- User: "places where trees from the canopy and parallax still disagree. they aren't common". On finest tiles they agree (`KerbinProbe.differ`, 58 N: 33,507 oaks and pines stand, 33,458 wanted). The canopy of **level 11 and 10** tiles did not know the trees that would stand there later:
  it read the woods' mask at its own, coarser points (level 11: 6 % of the canopy without trees, 12 % of the trees without canopy) or a density and another noise (level 10). So the woods changed shape as a tile split, 3 to 12 km off.
- Now the plugin works out the mask at the points the finest tiles will have (`woods()` in `kerbinMap.h`, 29 or 57 points a side) and hands it to the canopy as a small picture (`_Woods`). `kerbinTool woods`: 131,840 points on 3296 quads, none differs; 586 ns a point, on worker threads.
- Flown at 400 and 700 m/s over the steep woods 135 km west: 0 gaps in 22160 and 2556 wooded tiles, frame 7.4 ms median, 13.5 at 99 % (as before).
- Level 9 and coarser (12 km and more) keep density and noise: single crowns are not seen there.

### White trees in rain (2026-12-25)
- User: "around 60 degrees Lat, sometimes the canopy draws trees white". They were **Parallax's own far trees**, 800 m and more away, in or after rain, at any latitude. EVE's wet surfaces lay puddles, mirrors of the white sky, on all that faces straight up; the flat pictures that stand for far trees say
  they do, all over. `terrainSmoothness` 0 does not help: puddles are a term of their own.
- `Dry()` in `KerbinTrees.cs` leans such normals to .97 (14 deg; .98 is enough, `KerbinProbe.tilt`), in Parallax's own copies of the meshes. Each tree is turned another way, so a wood stays as bright. The canopy's flat tops, far off, do the same pixel by pixel.
- `tools/farm/kerbinWet.py` takes dry and soaked pictures of one place. `logs/kerbinGame/differ/{tilt,wetfix}/sheet.png`.

### Sea ice of our own (2026-12-26) [user's idea: "can you use the canopy system for ice?"]
- **Before:** Parallax's flat floes, by noise, in every sea its biome map calls cold: from 60 deg on, where our climate has 10 C. Now `!Scatter` for those three (`FLOES` in `config.py`).
- **Where** (`../seaIce.py`, `Map::ice` in `kerbinMap.h`): yearly mean over the water + currents. Kerbin has no tilt, so no seasons: the edge stands still, all ice is old. Cold currents (to -8 K) on the western side of oceans, warm (+5 K) on the eastern,
  enclosed seas -4 K, reach 350 km; they are baked into `ground.bin`'s WARM layer over sea (no other layer changed), eddies of 90, 24 and 7 km are added at run time. Share under ice 0 at +1 C, whole from -6 C; floes grow with cold; whole ice along cold coasts.
  Result: 65 to 70 deg 11 % of the sea in the north, 5 % in the south; 70 to 75 deg 50 and 45 %; none below 65. Map: `logs/kerbinGame/ice/map.png`.
- **How** (`KerbinIce.cs`, `canopy/Ice.shader`): a sheet at sea level over each quad of level 4 and finer with ice; 8, 3 or 1 layers up to 2.2 m, cut to floes. No pictures: a floe (3 km, 800 m, 200 m) is worked out from its place in whole cells, so it is the same from any distance.
  Leads, young ice, pressure ridges. What is smaller than a pixel turns into its share, dithered.
- **Icebergs** stay Parallax's `GiantBerg`, 100 to 600 m instead of all 1.2 km, in swarms with the cold currents over water deeper than 120 m (`BERG`), drawn to 60 km.
- **The ice has no colliders**: a craft lands in the water under it.
- Good places: 71.43 -52.12 (loose edge), 72.12 -28.90 (broken plates), 70.75 -77.97 (frozen bay), 75.16 -9.60 (closed pack), -64.80 -3.27 (bergs). Pictures: `logs/kerbinGame/{ice4,time,final}/`.

### From space (2026-12-26)
- **Before:** at 50 to 56 km the game went over to the orbit map (1.15 km a pixel). There Parallax's `FromTerrain` laid its grass over the globe, kilometres wide, and our canopy stayed switched on as dark rags: a quad of a switched-off terrain still says it is visible (`Canopy.Seen`).
- **Now** terrain, canopy and ice last to 160 km (`FADE` in `config.py`), above that the plain map, with woods and sea ice painted in. Canopy on quads of level 5 to 9 gets the density as a picture (`KerbinPlants.Share`); when a pixel holds whole patches (25 to 90 m) the shader goes over to average cover.
- **Colour match** at the switch, 158 against 176 km (`tools/farm/sameSpot.py`): land within 10 of 255, open sea within 8 (outside the sun's glint). Land needs no correction, woods .40 instead of .86, and `_SpecularIntensity` 0: that veil hid all woods. Parallax's configs cannot set it, `Canopy.Matt()` does.
- **Night side glowed grey** (user, tracking station): `Custom/ParallaxScaledBaked` adds the ore scan's picture `_ResourceMap` to every pixel but does not declare it (`ParallaxScaled` does, as black), so without a scan Unity puts in its grey stand-in: +.15 of light everywhere, day too.
  `Canopy.Matt()` gives it a clear picture while the body has no scan of its own; a real scan still shows. The first colour match (land x .67, woods .22) was tuned against that grey. Shader source: github.com/Gameslinx/Parallax-Continued.
- **Title screen: sea pale, land dark** (user): the planet there is a copy with its own material (`MainMenu.envLogic.areas`, made anew each time that scene loads), drawn by the shader's *forward* pass. There `_OceanSpecularPower` .5, right for the game's deferred pass, is a pale sheet over all water, by night too.
  `Canopy.Matt()` gives that copy power 30, strength .5, and the two cures above. The blue over its land is Scatterer's.
- **Frames** (ms, median / 99 %, 1600x900, no cap): 700 m/s over woods 5.1 / 12.6, no holes; over ice 4.3 / 9.4; 2300 m/s at 100 km 3.6 / 5.3.

### Shimmer where trees give way to the canopy (2026-12-26)
- User: "I'm seeing some flickering where trees are switching canopy to parallax billboard". Not the tiles: in flight at 120 to 300 m/s no wooded tile was ever without cover, none went back and forth (`KerbinProbe.gaps`, `.turns`).
- **Cause:** the canopy faded in through a dither of the *screen's* pixels, and the rain cure (`White trees in rain`) leaned the treetops by another. DLSS does not average a pattern that is the same in every frame: fine diagonal stripes stood still while the woods slid under them.
- **Now** the chance belongs to the place on the ground (`chance()` in `Canopy.shader`, hashed alpha testing): cells of a crown or larger, never under some pixels wide. So a crown comes or goes once, as a whole. The same for patches seen from high up.
- Proof (`tools/farm/kerbinFlicker.py`, films 24 frames in flight): the pattern's needle in the spectrum of the films' mean, from 1500 m up: 689 -> 154 (single trees alone 99). `logs/kerbinGame/flicker/high/compare.png`: before, after, single trees.
- **The sea ice still has the old dither** (`Ice.shader`, `grain`), where floes are smaller than a pixel.

### The space center, 4 km further east (2026-12-26)
- User: "we should probably move the space center closer to the coast". From 5.9 km to the nearest water (8.0 due east) to 3.5 (3.9): `KSC` in `config.py`, -0.0740, -74.4476. The coast itself did not change.
- Kopernicus' `SpaceCenter` node moves buildings and launch places; `export.py site cfg` moves the level ground (first bytes of `ground.bin`, seconds) and writes the cfg. It ends 3.2 km out (was 4.8): wider, it lifts the sea floor and thins the beach.
- Checked on kscale1: buildings, pad and runway 7.8 and 3.6 m over the ground at their spawn points, a plane stands on both, space center scene. MechJeb's pad and runways are corrected in the same cfg (they were stock's degrees, 0.7 km off already).
- `height16k.r16`, the orbit map and `checkWhole.py` keep the old level spot (it lies in the meadow west of the runway). `HOME` in `tools/farm/` and `region.py` is still stock's place: "km west of the space center" in these notes counts from there.
- New: `KerbinProbe.site` (where everything stands), `tools/farm/farmBoot.sh` (probe rebuilt, instance back at its menu).

### Traps
- **No dither by screen pixel** in anything that moves: tie it to the ground.
- **Look at the night side too**, from the tracking station: `KerbinProbe.map from=135 distance=900` (`tools/farm/KerbinProbe.cs`). And at the title screen: `KerbinProbe.scaled` works there, `KerbinProbe.title` goes back to it. Try another orbit map without a restart: `KerbinProbe.scaled map=Z:/path/Color.dds`.
- **One photo in motion proves nothing**: the smear differs from frame to frame, and twice a broken fix looked good. Read the numbers (`KerbinProbe.grab`), or take four photos of each, alternating.
- Unity draws upside down into textures (`_ProjectionParams.x` = -1): a full-screen pass that rebuilds positions from depth must turn y. A craft in the middle of the picture hides the mistake.
- A shader's own stencil value does not survive: Unity overrides it while it draws the deferred geometry.
- The game's `Z:` is Linux's `/`; plain `/tmp` is not.
- **Kerbin's stock land classes add their colour** to whatever the ground has (`PQSLandControl _LandClassOcean`, order 9999991). TPR hides it by writing its map later; our ground runs at order 10, so beaches and shallows went white and all grass was too
  bright. `MiniSystemKerbinLandClass.cfg` turns their colours off. Every colour tuned by eye before that was tuned against it.
- **Parallax's ground takes every height for 1500 km** when the planet's textures were loaded before it asks for them (`EventHandler.RequestLoad` returns early, `_PlanetRadius` stays 0): tiles with two ground textures show the upper one only, so every shore has
  hard square edges, on TPR's Kerbin too. `KerbinGround.cs` sets the radius each frame, for whichever planet is near.
- No tone mapping in this game: under a bright cloud the ground shows about 1.8 times its mesh colour. `Shown()` presses sand down, only in the game's mesh, not in the orbit map.
- **Snow needs more than white.** Parallax multiplies the mesh colour by its texture's brightness + .5: sand 1.23, grass 1.09, the rubble above 3.5 km .83, and few clouds stand above a peak to light it. Snow at .59 showed as .25, plain rock. Mesh colours are floats and may pass 1: 1.6 up there, .85 low down.
- A helper DLL sees the game's drive, not Linux's: `/tmp/x` is another folder there. Use `X:/minisystem/...` (X: is the home folder).
- `kerbinTour.py` over deep water: the probe sinks to the sea floor and the pictures are black.
- **Parallax's `mode = Baked` loses the ground's pictures**: it unloads them with the orbit map and never loads them again. Ground black or poison green, trees fine, no error in the log. `mode = Custom` with `customShaderName = Custom/ParallaxScaledBaked` is the same shader and loads them.
- Seen from high up that fault does not show. After any change to the orbit map look at the ground at 250 m, freshly loaded and after a trip above 172 km.
- Dark blue land from above is cloud shadow: `KerbinProbe.layers hide=Clouds` hides the clouds, not their shadows. `KerbinProbe.scaled` turns the orbit map's numbers live, `tools/farm/reshade.sh` swaps our shaders without a restart.
- White sand under a bright cloud on **TPR's** Kerbin is another thing: Deferred's `ambientBrightness` 0.9 (its default); at 0.6 nothing clips. It is the user's install and dims shade in the whole game: not changed.
- Parallax's binormal is cross(tangent, normal), Unity's the other way round; one corner of its `pine2` has no tangent. Both only matter to whoever draws its meshes outside Parallax.
- The other launch sites are not levelled ("forget about other sites, we'll deal with em later"); Mahi Mahi stands at 540 m under the sea.
- `KSP.log` is written in blocks: an idle scene shows nothing until the next load.
