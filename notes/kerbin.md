# The procedural Kerbin

Started 2026-12-24. **Nothing built yet, nothing in the mod.** [U] = user's words or decision, [P] = Claude's proposal, not judged yet. Rules for every body: `procPlanets.md`. Fine noise:
`erosionNoise.md`.

## Decisions [U, 2026-12-24]
- "keep things simple and innocent, kerbin is kind of like a nursery in the game".
- "mountains should be sized like real mountains".
- "keep stock's biome layout, but overhaul all the biomes".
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
1. **One region first:** 600 x 600 km round the space center: coast, meadows, highlands, the western range and the edge of a desert. Most seen, and it sets the style.
2. Then small tiles for the biomes it lacks: badlands, tundra, ice cap, ice shelf.
3. Then the whole planet with the approved recipes: stock's coast and biomes as input, erosion simulation, biome borders redrawn to follow the ground within about 20 km.
4. Then the game: height, colour and biome maps, terrain plugin (the Mun's plumbing), ground textures and plants per biome, space center.

Rules: one plain idea per biome; round and gentle by default, sharp only in mountains and badlands; tame near the space center, wilder further away; a few big rivers wide and low enough to hold real water.
Lowlands at Earth's own relief, mountains 1.2 to 1.6 times Earth's.

| Biome | Idea |
|---|---|
| Grasslands | rolling meadows with patches of wood; easy to land on nearly anywhere |
| Highlands | round green hills, broad valleys |
| Mountains | few, clear ranges with snowy tops, green valleys between |
| Shores | long pale beaches, lagoons, now and then white cliffs |
| Water | pale turquoise shallows, then deep blue |
| Deserts | golden dunes, a few table mountains |
| Badlands | striped red canyons |
| Tundra | low hills, ponds, autumn colours |
| Ice caps, ice shelves | smooth white dome; flat shelf that ends in a cliff, icebergs |
