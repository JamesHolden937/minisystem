# Our ground against Parallax, every biome (2026-12-31)

My judgement from stills, not the user's. Each picture: Parallax left, ours right; noon, no EVE. `close` is 1.7 m up, `wide` 220 m. Pictures: `img/groundBiomes/`.
Make them again: `tools/ground/game/biomes.py [BIOME ..]` (test copy; head of the file). Full-size PNGs: `logs/ground/biomes/` (not in git). Spots: `game/biomes.json`.
Not judged: motion, other sun heights, weather, the change-over at 30 km.

## Overall
Ours wins clearly close up wherever grass grows, and on mountains. It does not yet win from 220 m up: bare ground goes smooth and empty, grass ground goes speckled. Not ready for the live game because of the ice and the highlands from above.

## Work list, worst first
Open on ice: close up (1.7 m) the snow is smooth dunes with no grain, and a thin dark line crosses the northern shelf's close shot (cause not checked).

**Items 1 and 2 dealt with later on 2026-12-31** (`ground.md`, "The ice sheets"; ice pictures and their table rows redone 2027-01-01, the rest of the table is from before).
1. **Ice is not white** (ice cap, both shelves). Ours smooth grey-brown, Parallax grainy brown; the map says .94,.95,.98. Noon sun is only some 10 deg there, which explains dimness but not the brown. Cause not known. Start: the same spot from orbit, then with our albedo drawn unlit.
2. **Faults on ice, ours only:** dark holes near the horizon; a fine regular grid (moire) in the wide shots; scratch-like straw on the ice close up (the meadow's litter drawn on bare ground).
3. (Dealt with 2027-01-01, `ground.md` "Upland moor"; highlands, mountains, grasslands pictures redone.) **Highlands from above:** yellow-green-rust speckle like crumpled moss, and Parallax's bare rock patches are gone. Calm the turf's colour spread and put rock outcrops back (`Rocky`/`Bare` in `Common.cginc`).
4. **Bare ground from above** (desert, badlands, shore sand): featureless. Needs forms of 10 to 200 m: dunes, washes, stony patches.
5. **Sand ripples** close up: straight, evenly spaced stripes. Bend, branch and break them.
6. **Rows in the grass** at middle distance on the mountain meadow (`mountains_close`, ours): looks ploughed. Suspect the sowing grid in `Tiles.compute`; not checked.
7. **Shores from above:** Parallax's rippled sand is nicer; ours has a blotchy speckled fringe round the trees.
8. **Rock from far** looks like crumpled leather, olive (`mountains_wide`).

## By biome

| Biome | Close | Wide |
|---|---|---|
| Grasslands | [ours, far better](img/groundBiomes/grasslands_close.jpg): dense grass, Parallax has sparse flat blades | [same](img/groundBiomes/grasslands_wide.jpg): nearly all trees |
| Highlands | [ours, far better](img/groundBiomes/highlands_close.jpg) | [Parallax](img/groundBiomes/highlands_wide.jpg): item 3 |
| Mountains | [ours, far better](img/groundBiomes/mountains_close.jpg): grass, rock, snow; item 6 | [ours](img/groundBiomes/mountains_wide.jpg): item 8 |
| Shores | [ours](img/groundBiomes/shores_close.jpg) | [Parallax](img/groundBiomes/shores_wide.jpg): item 7 |
| Deserts | [ours, slightly](img/groundBiomes/deserts_close.jpg): reads as sand, Parallax as yellow turf; item 5 | [even, both dull](img/groundBiomes/deserts_wide.jpg) |
| Badlands | [ours, slightly](img/groundBiomes/badlands_close.jpg): pebbles; much straw for a badland | [Parallax, slightly](img/groundBiomes/badlands_wide.jpg): ours smooth and pinker |
| Tundra | [ours](img/groundBiomes/tundra_close.jpg): tufts and earth; bare patch large | [ours, slightly](img/groundBiomes/tundra_wide.jpg): colour and relief, a bit crumpled |
| Ice Caps | [ours, better (2027-01-01)](img/groundBiomes/ice_close.jpg) | [ours, better (2027-01-01)](img/groundBiomes/ice_wide.jpg) |
| Northern Ice Shelf | [ours, better (2027-01-01)](img/groundBiomes/northernShelf_close.jpg) | [ours, better (2027-01-01)](img/groundBiomes/northernShelf_wide.jpg) |
| Southern Ice Shelf | [ours, better (2027-01-01)](img/groundBiomes/southernShelf_close.jpg) | [ours, better (2027-01-01)](img/groundBiomes/southernShelf_wide.jpg) |
| Water | [same](img/groundBiomes/water_close.jpg) (not our shader) | [same](img/groundBiomes/water_wide.jpg) |

## Seen in passing, not our shader
- Oak bark shows a zebra pattern in both (`grasslands_close`, `shores_close`).
- The sea shows a rectangle's edges near the horizon in both (`water_wide`).
- Parallax's highlands close shot has blue slivers, as if holes in the ground; cause unknown.
