# The procedural Kerbin

Started 2026-12-24. **The space center region exists offline; nothing is in the mod.** The user has not judged the pictures yet. [U] = user's words or decision, [P] = Claude's proposal, not judged yet. Rules for every body: `procPlanets.md`. Fine noise:
`erosionNoise.md`.

## Decisions [U, 2026-12-24]
- "keep things simple and innocent, kerbin is kind of like a nursery in the game".
- "mountains should be sized like real mountains".
- "I don't think we should calm the planet too much, I think material and greenery give the nursury feel. it is a game, and flat reads as boring, not peaceful". So: innocent through colour, plants and
  ground materials, not through flat land.
- "keep stock's biome layout, but overhaul all the biomes".
- "I think blending biomes better than stock would be nice". The user also asked whether there should be snow; [P]: yes, on high peaks and in the polar biomes only.
- Earlier: a bit greener than Earth, must please others too; tiny biome "Cornfield"; one stretch of fjords on the equator (`worlds.md`).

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
.venv/bin/python tools/kerbin/view.py [name] # map, compare, snow (with and without), eleven views, sheet -> logs/procKerbin/<name>.png
```
- **How:** stock's coast (smoothed, then coves and capes of real size on rugged stretches, long beaches elsewhere) and stock's biomes (borders wander by a few km) set how fast the ground rises; rivers erode it
  on four grids, 4.6 km to 576 m (`erode.cpp`). Then flat valley floors, a few river mouths with real water, beaches, a pale shelf, the space center's plain at 64 m and a lone 400 m hill 14 km west of it.
  `ground.cpp` adds the fine recipes of `tools/erosion/biomes.h`: 88 million points in 2.5 s on 16 threads.
- **Biome borders** (`settle()` in `region.py`, after the erosion): stock's layout blurred by 7.5 km, then high ground pulls towards mountains and highlands, wet valleys towards grassland, dry low ground
  towards desert. 89.1 % of the land outside stock's shore strip keeps its biome (93.6 % before); 89 % of the land above 2.5 km is mountain biome (`check.py` asks for 85 and 80).
- **Blending of materials** (`view.py`), never a cross-fade of two colours: plants of one biome reach into the next in patches (heather on tops, meadow in hollows). How dry a place is (`dry` in `region.npz`,
  0 to 1) is a field of its own: meadow, then straw with single trees, then sand between tussocks, then dunes; the shore strip is as dry as the land behind it.
- **Height belts in the mountains:** woods to about 1.75 km, meadows, more and more bare rock from 1.9 to 3 km, snow from about 2.9 km (1.4 % of the land here lies above that), lower in gullies, in patches at its
  edge. Slope: snow thins from about 45 deg and is gone by about 55. For the whole planet [P]: the snow line falls towards the poles and meets the ground in the tundra and ice biomes.
- **Check:** 99.2 % of the map agrees with stock on land or sea, the new shore lies 1.4 km from stock's on average; no ponds or islets under 13 km2 (one-pixel ponds used to dig funnels into the land).
- **Relief, rms m by width** (<12, <24, <48, <96 km), same land: live game 139, 142, 174, 170; new 195, 118, 136, 131. So more small relief and less wide relief.
  Western range 290, 151, 192, 229 and 4.7 km high; the real Alps, measured the same way on the farm's 2.4 km Earth map, 233, 149, 129, 126
  and 3.5 km. Grass hills 50 km west of the space center 99, 56, 62, 74; Scotland 88, 44, 46, 46.
- **What made it work:** a fixed random factor on each flow direction (else valleys run ruler-straight along the grid's diagonals); slope falling with drained area^0.58, not 0.5 (keeps the inland low while the
  hills stay lively); a mountain biome at 3 to 5 times the uplift of its surroundings, or the highest peaks end up in the highlands.
- **Weak spots:** the first 10 km behind the coast are still quite level; trees, flowers and colours exist only in
  the viewer; the desert's dunes are faint.
