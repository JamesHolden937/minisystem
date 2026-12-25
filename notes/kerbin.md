# The procedural Kerbin

Started 2026-12-24. **The space center region, eight samples of coast and a planet-wide map of what stands where exist offline; nothing is in the mod.** The user likes the dense forests and has not judged the rest. [U] = user's words or decision, [P] = Claude's proposal, not judged yet. Rules for every body: `procPlanets.md`. Fine noise:
`erosionNoise.md`.

## Decisions [U, 2026-12-24]
- "keep things simple and innocent, kerbin is kind of like a nursery in the game".
- "mountains should be sized like real mountains".
- "I don't think we should calm the planet too much, I think material and greenery give the nursury feel. it is a game, and flat reads as boring, not peaceful". So: innocent through colour, plants and
  ground materials, not through flat land.
- "keep stock's biome layout, but overhaul all the biomes".
- "I think blending biomes better than stock would be nice". The user also asked whether there should be snow; decided by the climate, below.
- "kerbin is super important to get right. it should be an absolutely stunning gorgeous home, yet feel a bit to simple for our grand ambitions. and make it recognizably stock kerbin".
- Coast: "we have an entire planet so we should do all sorts of coastline. straight coastlines, fjords, weird gulf of mexico strip of islands thing, and other things". Then: "we have thouosands of kilos of
  coastline, don't cram it all here. do what makes sense here". So: one kind per long stretch, each where stock's map already hints at it; the space center keeps a plain coast.
- "how do we make kerbin feel beautiful but just not enough?" Claude proposed taming it; the user chose instead to make Laythe really alien (`worlds.md`, Principles). So nothing here gets toned down for
  contrast; the 400 m cliffs stay. Only the ring islands should go: stock Laythe is made of them (`worlds.md`) [P].
- Distant woods: "trees merge into a canopy further out, maybe you could raise the ground and use a procedural texture?" Prototyped, see "Canopy".
- Earlier: a bit greener than Earth, must please others too; tiny biome "Cornfield"; one stretch of fjords on the equator (`worlds.md`).

- Placing [2026-12-25]: "we probably shouldn't be hand placing anything, except for the stock height map and biome map as reference. Everything else should be logically generated." Exception kept because the user
  asked for it: one tiny stretch of fjords on the equator (not built).
- "Let's work on kerbin first" (before Laythe).

- Climate [2026-12-25]: "snow needs humidity too. Also you could place trees based on air density and humidity. you could probably simulate humidity yourself."

## Climate: `tools/kerbin/climate.py` (2026-12-25) [U: the idea; P: the rules]
```
.venv/bin/python tools/kerbin/climate.py         # 10 s: climate.npz (rain, humidity, snow line, tree line, woods; 9 km a pixel), climate.png. Before planet.py and view.py, which read it
.venv/bin/python tools/kerbin/climate.py earth   # the same simulation on the real Earth, against measured rain at 52 places
.venv/bin/python tools/kerbin/climate.py tune    # looks for better knobs, on Earth only (SEED, GRID, ROUNDS)
```
- **Simulation:** water evaporates from the sea (and from land that got rain), winds carry it, it falls where air is nearly full, where it climbs, where winds meet. Winds from Kerbin's size and day: trade winds to 34 deg,
  westerlies to 65, highs over the oceans that make west coasts dry and east coasts wet. No tilt, so the rain belt stays at the equator (it wanders up to 7 deg with the weather [P]).
- **Tested on Earth**, where it was tuned: Sahara, Namib, Atacama, Gobi, Amazon come out in place. Single places are off by a typical factor of 3.2, half of them within a factor of 2, rank agreement 0.71 (a guess from latitude alone,
  fitted to the same places: 3.8, 38 %). Worst: India, whose rain comes from seasons, which Kerbin lacks. Trust the pattern, not a number. The measured values are from memory, rounded.
- **Kerbin:** wet belt within some 8 deg of the equator (the space center is in it), dry from 15 to 40 deg, wet again from 45 to 65 deg.
- **Stock's biomes win** where they disagree: rain is held inside what each biome needs to look as it does (`RANGE`), which leaves 41 % of the land as simulated, raises 50 %, lowers 9 %. Raised: stock's grassland at 20 to 40 deg, where
  the simulation gives 100 to 250 mm. Lowered: **stock's big desert lies in the rain belt**, no physics here explains it. Its badlands do fit (drier than 74 % of the other land near the equator).
- **Snow** lies where more falls than melts (4 mm a day per degree, counting the warm hours of each day). So wet mountains are white lower down: at the equator from 3.6 km in the wettest tenth, 4.1 in the driest; 30 deg 2.9 and 3.2;
  60 deg 1.6 and 1.9. 9 % of the land. West of the space center from 3.7 km. Stock's ice biomes are ice whatever the rain.
- **Trees** need rain against evaporation (none under 0.3 of it, closed woods from 1.0; Holdridge's life zones), a daily mean above 5.5 C, and air of 0.67 to 0.80 kg/m3 (none to full; Earth's highest trees and closed woods). On Kerbin
  the cold ends them first at every latitude (3.3 km at the equator, 1.9 at 30 deg, 0.5 at 60); thin air only thins the woods above 2.9 km near the equator. Woods could cover 41 % of the land.
- In the viewer: closed woods where wet, lighter grass with single trees where dry, no hard border.

## What stands where: `tools/kerbin/{air,waves,planet}.py` (2026-12-25) [P: every rule]
Order, each reads the ones before: `climate.py`, `waves.py`, `rivers.py`, `planet.py`, `region.py [places]`, `view.py`. **Water is what lies below sea level in stock's height map, not what its biome map paints as Water** (`load()` in `planet.py`):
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

**Coast: three questions, two overrules.** How high is the land behind (mean stock height within 30 km, as a rank among all coasts), how high are the waves (`waves.py`, m), how much sand do the rivers bring (sediment of all rivers per km of
shore, spread 60 km along by the waves; rank). All averaged along the shore; a kind then holds for a stretch.

| | waves under some 0.45 m | higher waves |
|---|---|---|
| low land, **or plenty of sand** (upper quarter or so; it also counts as shallow, the sand builds the sea floor up) | quiet gentle shore | shallow water: strip islands; deep: long straight beach |
| hills, little sand | drowned river valleys | coves and headlands |
| high land, little sand | drowned river valleys | cliffs |

- **Why sand** [U, 2026-12-25, about cliffs at the space center: "seems quite out of place. wouldn't strip islands feel better?"]: without it the rule put cliffs there, because stock's land behind is high. But that coast gets more river sand
  than 95 % of all (4000 mm of rain, mountains 100 km behind), and sand in front of a coast keeps the waves off the rock. Like Guatemala's Pacific coast. Only the steepest few per cent of coasts stay rock in spite of sand.
  Measures that do not help: width of the plain before the hills (stock has hills nearer here than at 84 % of coasts); stock's height agrees with our own ground behind the shore only at 0.40.
- Overruled by stock's ice (ice front), by a river of more than 15 km3 a year (simulated rain less evaporation) into sheltered water (delta), and by cold (ice reached the sea in an ice age 10 K colder: beyond about 60 deg):
  hills become fjords, low land a thousand islands.
- **Waves** (`waves.py`): from every shore point 36 rays run out over open water; along each the simulated wind that blows towards the shore raises waves by the usual growth law, far swell runs on and fades. Set on the real Earth:
  35 coasts, typical error 0.40 m, correlation 0.84 (known values from memory, rounded). Kerbin: half its coasts under 0.47 m, highest 1.5; its seas are small. All coasts of Earth simulated the same way: 0.65.
- **Look at the finished ground, not only the 576 m map** (`check.py` does now): cliff walls had lifted all land behind them, the space center to 120 m behind a 146 m rim, and no overview picture showed it.
- Shares of the shore: `planet.py` prints them (quiet 21 %, strip islands 17, coves 13, drowned valleys 12, straight 10, ice front 8, low islands 6, cliffs 5, fjords 4, deltas 4).
- **The generator obeys these rules** (`rules()` in `region.py`, 2026-12-25): every kind of shore that the rules put in a square is worked out by `shores.py` for the whole square, then blended by nearest shore over 11 km. Cliffs grow with
  the land behind, 40 to 400 m. Deltas: one fan per great river, sized by its water, opening where the traced river comes down. Samples stand where a kind is purest on a mainland (`samples` in `planet.npz`), not at chosen places.
- **The space center** [U, 2026-12-25: "what happens if you don't hand shape space center coast, I'm fine with that"]: nothing of its shore is shaped by hand any more. By rule: strip islands
  and lagoons in front of it and for 250 km to the north, a long straight beach to the south; a river winds into the lagoon some 30 km north. Forced: level ground at 64 m within 2.4 km, fading out by 6.5; and stock's shore is
  moved out by 5 km there **before** the coast is built (`move` in `region.py`), so that it ends up 4 km off and the lagoon forms in front of it; moved afterwards, it filled the lagoon in.
  Two of stock's small islands (one with the old airfield) are put back because the smoothing would lose them; islands under 1500 km2 keep their own shape everywhere, or the strip recipe lays bars round them.
- **In the live game the space center stands on a flat square of about 15 km, a peninsula** (measured on mini0, `tools/farm/kscGround.py`, `logs/procKerbin/spaceCenterShore.png`): the game stamps a height picture there (`MapDecalTangent`
  "KSC", radius 7500, in TPR's `03_Kerbin.cfg`), on top of a small boxy cape in stock's own map. **When our Kerbin goes into the game that stamp must go or shrink**, or the square comes back.

**Rivers: one network for the whole planet** (`tools/kerbin/rivers.{py,cpp}`, 2026-12-25; 30 s) [U: "yes, but your rivers look very straight and geometric right now", to more rivers than stock, stock's kept]
- **Which places are rivers:** runoff (simulated rain less evaporation) runs over land that keeps rising by biome, and the water wears it down until valleys stand (stream power, 2048 x 1024). Traced from 4 km3 a year up: 239 reach the sea,
  62 of them with over 15 km3; 69,000 km in all. A swell of hard rock turns rivers away from the space center: none within 25 km.
- **Stock's great river** in the northwest (over 1000 km, 40 N, 155 to 136 W) stays: its channel starts at sea level, so the water finds it; 92 % of stock's long river length has ours within 9 km. The "river" in the southeast (28 S, 78 E) is a
  chain of long lakes in stock's height map and stays that.
- **Water only at sea level** (KSP): rivers under 8 km3 a year hold none; from 22 km3 they are cut down as far up as they would run under 34 m. 15,000 km hold water, 3200 of it stock's. Above that the bed is a green valley floor.
- **Shape:** traced cells are smoothed, moved by noise that depends on the place only (so junctions stay joined), and given meanders of about 11 widths where the ground is flat. Directions within 3 deg of the grid's eight: 13 %, as chance
  gives. Length against the straight line over 50 km: 1.5 (Earth's mostly 1.1 to 2). Half width 0.42 to 1.1 km: a bit over real, a 576 m pixel cannot hold less.
- **In the ground** (`streams()` in `region.py`): rivers with water are arms of the sea with green banks, and wind on to our shore where it lies further out than stock's; above, the eroded land drains into the given bed. `check.py`: unbroken from pixel to pixel.
- **Sand** is now sediment: `mud()`, Syvitski and Milliman's formula (water, basin, height, warmth). On 18 real rivers its spread is a factor 3.7, water alone 4.7 (without the Yellow river 3.1 and 3.7); absolute values about 2 times too high,
  only the ranks are used. The space center's coast: top 10 %.
- To do: rivers end bluntly where their water begins; a painted stream bed above that would hide it.

**Mountains: origin x carving.** Origin gives the plan (which way ridges run, where the steep side is), climate gives the shapes cut into it.
- Origin, one per range (102 ranges of stock's mountain biome), from its shape and its distance to water: under 3500 km2: lone mountain; within 150 km of a gulf or strait: tilted blocks, steep towards the water (a young
  rift); within 260 km of the open sea and longish: coast range with volcanoes in a row; long and inland: folded ranges, parallel ridges; else a high massif. Highlands with no range near: old worn hills. Deserts and
  badlands: table mountains and canyons. Share of the high and dry land: folds 19 %, worn 20, tables 20, blocks 12, massifs 12, volcanoes 10, lone 6.
- Carving [P, not built]: above the ice age's snow line (2.9 km at the equator, 1.4 at 30 deg, 0.7 at 50, the sea at 60) sharp peaks, round-headed bowls, wide U valleys; below it rivers cut V valleys; dry land keeps bare steps.
- Limits: stock's ranges are mostly stubby (median 1.8 times as long as wide), so the origins are a reading of its shapes, not a reconstruction of real plates. Thresholds chosen so that no kind takes over.
- **Not built yet:** `region.py` still makes one kind of mountain everywhere.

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

## Approach [P]
1. **One region first** (built, see below): 600 x 600 km round the space center: coast, meadows, highlands, the western range and the edge of a desert. Most seen, and it sets the style.
2. Then small tiles for the biomes it lacks: badlands, tundra, ice cap, ice shelf.
3. Then the whole planet with the approved recipes: stock's coast and biomes as input, erosion simulation, biome borders redrawn to follow the ground within about 20 km.
4. Then the game: height, colour and biome maps, terrain plugin (the Mun's plumbing), ground textures and plants per biome, space center.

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

## The space center region, offline: `tools/kerbin/` (2026-12-24)
```
.venv/bin/python tools/kerbin/region.py      # 20 s: height map at 576 m a pixel (what a 16k planet map holds), biome weights -> logs/procKerbin/region.npz
.venv/bin/python tools/kerbin/check.py       # space center dry and level by the sea, stock's coast and biomes kept, relief; exit 0 = all kept
.venv/bin/python tools/kerbin/view.py [name] # map, compare, snow (with and without), twelve views, sheet -> logs/procKerbin/<name>.png
```
- **How:** stock's coast (smoothed, then coves and capes of real size on rugged stretches, long beaches elsewhere) and stock's biomes (borders wander by a few km) set how fast the ground rises; rivers erode it
  on four grids, 4.6 km to 576 m (`erode.cpp`). Then flat valley floors, a few river mouths with real water, beaches, a pale shelf, the space center's level ground at 64 m.
  `ground.cpp` adds the fine recipes of `tools/erosion/biomes.h`: 88 million points in 2.5 s on 16 threads.
- **Shores here:** by rule, see "What stands where".
  Shore length against its outline at 160 km, with bays down to 10 / 20 / 40 km (`tools/earthCheck.py shore`): Earth, median 1.45 1.32 1.16, most winding quarter over 1.81 1.62 1.39; stock x2.5 1.66 1.48 1.28, in this
  region 1.57 1.28 1.14; live game 2.65 1.85 1.38 (flooded islets); ours 1.41 1.28 1.15 (hand-shaped version of 2026-12-24, not measured again).
- **The water's edge is placed inside the pixels** (from the smooth distance field); from the 576 m pixels alone every straight beach came out as waves of 1 to 2 km.
- **Colours** (`view.py`, 2026-12-24): moved towards stock's from orbit: deeper greens, olive brown uplands, navy sea with a pale rim, muted sand. Medians on the lit map, before -> now (stock's raw, unlit map): meadows
  122 172 61 -> 93 148 58 (57 70 46), highlands 95 134 64 -> 78 119 62 (54 57 41), desert 228 210 153 -> 221 203 153 (109 101 74), deep sea 26 72 122 -> 24 51 94 (13 26 41). Still livelier than stock on purpose.
  Side by side: `logs/procKerbin/stock_ours.png`.
- **Biome borders** (`settle()` in `region.py`, after the erosion): stock's layout blurred by 7.5 km, then high ground pulls towards mountains and highlands, wet valleys towards grassland, dry low ground
  towards desert. 89.0 % of the land outside stock's shore strip keeps its biome (93.6 % before); 89 % of the land above 2.5 km is mountain biome (`check.py` asks for 85 and 80).
- **Blending of materials** (`view.py`), never a cross-fade of two colours: plants of one biome reach into the next in patches (heather on tops, meadow in hollows). How dry a place is (`dry` in `region.npz`,
  0 to 1) is a field of its own: meadow, then straw with single trees, then sand between tussocks, then dunes; the shore strip is as dry as the land behind it.
- **Height belts in the mountains:** woods to about 1.75 km, meadows, more and more bare rock from 1.9 to 3 km, snow (heights: "What stands where"; the belts were 1.75, 1.9 to 3 and 2.9 km until 2026-12-25), lower in gullies, in patches at its
  edge. Slope: snow thins from about 45 deg and is gone by about 55.
- **Check:** 98.8 % of the map agrees with stock on land or sea, the new shore lies 4.3 km from stock's on average (95 % within 16.7: drowned valleys reach far inland, strip islands lie off the shore); no ponds under 5 km2, no islets under 1 km2 (one-pixel ponds used to dig funnels into the land).
- **Relief, rms m by width** (<12, <24, <48, <96 km), same land: live game 139, 142, 174, 170; new 196, 119, 137, 135. So more small relief and less wide relief.
  Western range 290, 151, 192, 229 and 4.7 km high; the real Alps, measured the same way on the farm's 2.4 km Earth map, 233, 149, 129, 126
  and 3.5 km. Grass hills 50 km west of the space center 99, 56, 62, 74; Scotland 88, 44, 46, 46.
- **What made it work:** a fixed random factor on each flow direction (else valleys run ruler-straight along the grid's diagonals); slope falling with drained area^0.58, not 0.5 (keeps the inland low while the
  hills stay lively); a mountain biome at 3 to 5 times the uplift of its surroundings, or the highest peaks end up in the highlands.
- **Weak spots:** the first 10 km behind the coast are still quite level; trees, flowers and colours exist only in
  the viewer; the desert's dunes are faint.

## Coast kinds as shapes: `tools/kerbin/shores.py`
```
.venv/bin/python tools/kerbin/region.py fjords barrier ..   # 460 km squares where the rules make that kind purest -> logs/procKerbin/sites/<name>/region.npz (several processes with different names may run side by side)
.venv/bin/python tools/kerbin/view.py shores [names]        # 40 s: shoreMaps.png, shoreViews.png
```
- Each kind is a function of the distance to stock's shore; fjords and drowned valleys first run a quick erosion, then let the sea fill the rivers' valleys. Snow, needle trees and the tree line follow the air temperature.
- Weak: the pictures' cameras are placed automatically, so coves and strip islands look duller there than they are; delta arms are at least 1 km wide (map pixels).
- Cliffs: a 576 m map cannot hold a wall. `ground.cpp` builds it from the wall's height and the distance to the shore, and lowers the map's own ramp in front of it. **In the game the terrain plugin must do the same.**

## Canopy: woods in the distance (2026-12-24) [user's idea, prototyped in the viewer only]
- Single trees to 3 km, beyond that one raised skin over the treetops (`shell()` in `view.py`): 20 to 40 m above the ground, crowns as bumps while a pixel can show them, then only light and dark swells; its
  edge shades the meadow. Woods keep their height and texture to the horizon instead of turning into flat green at 7 km. Picture: `logs/procKerbin/canopy.png` (old way above, new below).
- **For the game [P, not tried]:** a separate mesh over the far terrain squares, without collision. Raising the terrain itself would raise what craft land on. It would replace most of the far trees (3 to 5.5 ms a frame,
  above) and reach past Parallax's 10.5 km. Open: its own cost, and the change from trees to skin while flying.
