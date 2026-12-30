# The ground close up: our own shader instead of Parallax's (planned for Kerbin first)

Asked 2026-12-30: "finish kerbin first, throughly, as a proof of concept"; better ground close up; "a completely procedural high quality shader"; "should we make ground where there is grass scatter brown instead of green?" **So far only a test scene (`tools/ground/`), nothing in the game.**

## What Parallax does today (its shader source on GitHub, "All Rights Reserved": read, never copy)
- Four grounds, chosen by height and slope only: low (sand, to 7 m with our settings), mid (grass, to 2500-3500 m), high (rubble), steep. No biome, no mask. A desert at 300 m is the grass picture in yellow.
- Colour comes from the mesh, a point every 38 m. Pictures double in size with distance (17 m wide at 3 m, 270 m at 70 m), nothing hides repeats. Real bumps fade out by 30 m. No motion vectors (ours: `tools/planetMotion/`).
- Grass: 5 m patches of a few large blades, 0.025 and 0.015 patches a m2: a handful of blades a m2, to 320 and 400 m. No loose stones on Kerbin.

## Decided by the test: small things from pictures we make ourselves, large ones live
`make.cpp` makes the pictures by sums alone (no photographs, no licence): **rock** (4 m tile: broken faces at four sizes, cracks, lichen), **meadow** (2 m: soil crumbs, pebbles, 15,000 dead stems laid one on another). 2 x 2048 pictures a ground, 11 MB each kind compressed, 7 s for both.
`Ground.cginc`: laid out in hexagons, each from another place of the picture, so nothing repeats (Mikkelsen 2022); beds of the cliffs, worn and broken stretches, patches of 4 to 200 m by live noise.
- **All live** (`LIVE`) works, but looks worse (rock as if made of scales, meadow blotchy) and costs more once the ground is bent: every point of the bent mesh works out the whole noise again.
- **ms a frame**, 1920 x 1080 (what the game renders at 4K with DLSS 50 %), RTX 5070 Ti, OpenGL in Unity 2019.4, whole frame of the scene; an empty shader takes .53. Bumps reach 125 m, Parallax's 30 m:

  | | Parallax | Parallax, its light variant | ours, pictures | ours, live |
  |---|---|---|---|---|
  | meadow, 1.7 m / 30 m up | 1.90 / 1.78 | 1.61 / 1.53 | 1.62 / 1.46 | 1.99 / 1.60 |
  | cliff, 1.7 m / 30 m up | 1.91 / 1.97 | - / 1.66 | 2.23 / 2.38 | 5.26 / 5.68 |
  | the same without bumps, meadow | 1.78 / 1.78 | 1.53 / 1.53 | .76 / .65 | .84 / .63 |
  | meadow with its grass | 2.25 / 2.11 | 1.98 / 1.87 | 3.10 / 2.94 (our thick grass) | - |

  More than half of what the bumps cost is the shadow pass, which must be bent too (without it the ground lies in the shadow of its flat mesh). To save there: coarser bumps in the shadow pass.
- **Brown under grass: yes, with thick grass.** With grass as sparse as the game's it is a field of dirt with tufts. With ours (220 blades a m2 to 12 m, 80 wider ones to 60 m, 15 to 160 m) it gives the grass its depth. The brown must fade between 12 and 55 m into the average of blades and gaps, or a brown disc surrounds the craft from 30 m up.

## Not in the test, open
- In the game: its own mesh and floating origin (noise needs coordinates near the camera), D3D11, Deferred, wet ground (EVE), DLSS motion, wind, craft standing on bent ground (feet sink in or float: flatten the bumps round craft). Who draws: our material on Parallax's quads.
- Small dark specks where bare spots are meant (30 m up); pinholes in the bent rock; rock's bumps are stretched on steep faces.
- The other grounds, next section. Then stones, twigs, ferns.

## Grounds Kerbin needs: 16, two made (checked against `kerbinMap.h`, `look()`, 2026-12-30) [P]
| Ground | Where | Recipe |
|---|---|---|
| **meadow**, **grey rock** | grassland, highlands; steep ground | made |
| dry grass | savanna, desert edges | meadow, more straw and soil |
| moss and lichen | tundra, moor, near the tree line | meadow's stems and lichen |
| leaves; needles | under oaks; under pines | meadow's pieces in other shapes |
| soil and mud | river banks, deltas, bare spots | meadow's base, cracks |
| red banded rock; pale limestone | badlands; chalk and shore cliffs | rock, other colours and beds |
| scree; pebbles; stony desert | under cliffs; cold shores, river beds; flat desert | new, one for all three: heaped stones |
| beach sand; desert sand | shores and shallow sea bed; dunes | new, one for both: ripples |
| snow; ice | above the snow line; polar caps | new |

16 are about 180 MB at 2048. The map knows dryness, wetness, snow, chalk, banks, woods; **it has no scree, pebbles or stony desert yet**. The space center's lawns have a Parallax shader of their own (`ParallaxKSCTerrain`): they must match our meadow.
Later, with mountains of different origin (not built): dark volcanic rock.

## The test scene
`pack.py` (pictures) and `grass.py` (Parallax's grass models), the patches by `../kerbin/game/canopy/lab/patch.py hill 2.5 -78.3` and `side 28.24 -48.95`, Parallax's grass pictures by `LAB_DO=Pics.Run PICS="BUNDLE|name.dds,.." lab.sh`.
`shots.sh "m2 r30" pics+bumps+brown+thick now+grass` (`TIME=1`: frame times), options at the head of `Lab.cs`, `sheet.py` lays pictures side by side. 5 to 15 s a run; pictures in `logs/ground/` (not in git).
In the scene Parallax's shader gets no light from the sky: its black shade there is not the game's.
