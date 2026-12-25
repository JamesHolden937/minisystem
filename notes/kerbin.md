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
  on four grids, 4.6 km to 576 m (`erode.cpp`). Then flat valley floors, a few river mouths with real water, beaches, a pale shelf, the space center's plain at 64 m and a lone 400 m hill 14 km west of it.
  `ground.cpp` adds the fine recipes of `tools/erosion/biomes.h`: 88 million points in 2.5 s on 16 threads.
- **Shores** (`vary()`, 2026-12-24) [P; user asked "should we vary the coastline more, like IRL? or is that too unstockalike"]: they change character every 60 to 100 km: bays and capes, narrow inlets, small island
  groups, sand bars with lagoons. Stock's outline stays; nothing changes within 25 km of the space center. `COAST=plain` gives the shore without it. Picture: `logs/procKerbin/coasts.png`.
  Shore length against its outline at 160 km, with bays down to 10 / 20 / 40 km (`tools/earthCheck.py shore`): Earth, median 1.45 1.32 1.16, most winding quarter over 1.81 1.62 1.39; stock x2.5 1.66 1.48 1.28, in this
  region 1.57 1.28 1.14; live game 2.65 1.85 1.38 (flooded islets); ours plain 1.42 1.30 1.15, varied 1.70 1.31 1.16. **So stock is already more winding than Earth's typical coast.**
- **Biome borders** (`settle()` in `region.py`, after the erosion): stock's layout blurred by 7.5 km, then high ground pulls towards mountains and highlands, wet valleys towards grassland, dry low ground
  towards desert. 89.1 % of the land outside stock's shore strip keeps its biome (93.6 % before); 89 % of the land above 2.5 km is mountain biome (`check.py` asks for 85 and 80).
- **Blending of materials** (`view.py`), never a cross-fade of two colours: plants of one biome reach into the next in patches (heather on tops, meadow in hollows). How dry a place is (`dry` in `region.npz`,
  0 to 1) is a field of its own: meadow, then straw with single trees, then sand between tussocks, then dunes; the shore strip is as dry as the land behind it.
- **Height belts in the mountains:** woods to about 1.75 km, meadows, more and more bare rock from 1.9 to 3 km, snow from about 2.9 km (1.4 % of the land here lies above that), lower in gullies, in patches at its
  edge. Slope: snow thins from about 45 deg and is gone by about 55. For the whole planet [P]: the snow line falls towards the poles and meets the ground in the tundra and ice biomes.
- **Check:** 98.5 % of the map agrees with stock on land or sea, the new shore lies 4.2 km from stock's on average (95 % within 13; plain 99.2 %, 1.4 km); no ponds or islets under 13 km2 (one-pixel ponds used to dig funnels into the land).
- **Relief, rms m by width** (<12, <24, <48, <96 km), same land: live game 139, 142, 174, 170; new 195, 118, 136, 131. So more small relief and less wide relief.
  Western range 290, 151, 192, 229 and 4.7 km high; the real Alps, measured the same way on the farm's 2.4 km Earth map, 233, 149, 129, 126
  and 3.5 km. Grass hills 50 km west of the space center 99, 56, 62, 74; Scotland 88, 44, 46, 46.
- **What made it work:** a fixed random factor on each flow direction (else valleys run ruler-straight along the grid's diagonals); slope falling with drained area^0.58, not 0.5 (keeps the inland low while the
  hills stay lively); a mountain biome at 3 to 5 times the uplift of its surroundings, or the highest peaks end up in the highlands.
- **Weak spots:** the first 10 km behind the coast are still quite level; trees, flowers and colours exist only in
  the viewer; the desert's dunes are faint.
