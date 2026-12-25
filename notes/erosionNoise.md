# Erosion-like PQS noise for Kerbin

Offline prototype (2026-12-23), nothing in the game reads it; **the user has not judged the look**. User: a better noise layer than the PQS's for the planned
height maps, cheap, erosion-like, per biome; "use a simple standalone renderer, not Ksp".

- **Code:** `tools/erosion/erosionNoise.h` (the algorithm), `biomes.h` (11 recipes), `demo.cpp` (standalone renderer, simulation, cost, drainage check).
  `.venv/bin/python tools/erosion/demo.py sheet | compare Mountains .. | bench | stats` -> `logs/erosion/` (`biomes_{view,top}.png`, `compare_*.png`).
- **Method:** stripes that run down the slope the map already has, added as ridges and gullies, then repeated at half the size on the new slope, so small
  gullies branch off big ones (after Clay John's and Rune Skovbo Johansen's gully filters). Carried by the 4 corners of a 3D simplex cell, not 16 cells of
  a 2D grid: no seams or poles. The same kernel steered by wind, ice flow or the slope's contour makes dunes, drumlins, sastrugi, rifts, crevasses.
  Rock beds (badlands) are a step function of altitude after the gullies.
- **What made it work:** gully depth proportional to the slope (constant depth looked like crumpled paper), and a map that already has valleys. Noise only
  sharpens and branches the map's drainage; it cannot join rivers. So the height map must come from an erosion simulation (stream power, on a cubed
  sphere, not on the lon/lat image). The demo does that at 580 m/px (a 16k Kerbin map); its look on TPR's current map is untested.

## Cost
- ns per vertex, one core, C++ (gcc, AVX2), without reading map and gradient; not measured in KSP or Burst:

  | | 8 at a time | one by one |
  |---|---|---|
  | new noise, any biome (deserts dearest) | 20-54 | 135-360 |
  | Kerbin's current 45-octave stack | about 820-1120 (`pow` and the octave feedback stop vectorising) | 1390 |
  | 45 of its octaves, if fully vectorised | about 225 | |

- Border zones run two or more recipes. In Burst: sort a quad's vertices by biome, or run each recipe over the whole quad.
- To stay vectorised: everything inlined, constant octave counts, one loop per recipe, no `std::min/max` nested by reference, no unsigned-to-float
  conversion, no `atan2f`. One of these alone costs a factor of 7.

## Compared on the same map
- The current stack adds only fine grain (amplitude scaled to the biome, not the game's exact values); slope-damped fbm makes lumps and pits.
- Undrained hollows on a 38 m grid in the mountains: 1.8 m current, 11.4 m damped, 1.5 m new, 0 real simulation. In deserts, tundra, ice shelf and seabed
  the new noise has more hollows than the current stack (dunes, kettles, rifts and hills are meant to).
- Weak spots: grasslands are gentle, benches in badlands show as short broken cliffs, dune crests have sharp kinks, colours are only for the pictures.

## In the game
- Kerbin's finest vertices are about 38 m apart (radius 1500 km, `maxLevel` 12, assuming 15 cells per quad side), so the smallest gullies are about
  100-200 m wide; finer needs `maxLevel` 13+. In the game Kerbin runs at level 10, about 150 m (`mun.md`, "Mesh level").
- Needs height **and slope** of the map per vertex (cubic B-spline gives both), biome weights per vertex, and a plugin PQSMod with a BurstPQS job
  (Kopernicus cannot do this by cfg).
- **Next, if the user likes the look:** Kerbin's eroded height map, then the PQSMod. The Mun's layer (`mun.md`) comes first and needs the same plumbing.
