# The procedural Mun

Offline prototype: nothing in the game reads it yet. Rules for every body, map size and how orbit and ground must match: `procPlanets.md`.
[U] = the user's words or decision, [P] = Claude's proposal.

## Philosophy [U, 2026-12-23]
- "make it feel like the mun, but also feel real and believable ... keep the vibe, but make it believable".
- Everything must look logical, "not placed by noise". Less intimidating than the Moon (it is a first stop, not the end goal), but never "a grey
  pickleball" again.
- The live (TPR) Mun looks "fairly realistic" to the user; absolute layout is "not super important"; no "jnsq trap" (too different).
- Limits: keep about the current maximum heights; no near/far-side split or copied lunar layout; no in-game test until the user asks.

## What the stock Mun is remembered for [P, the map was built on it]
1. Pure grey (1.6 % saturation).
2. Craters everywhere, also inside the dark areas.
3. A few huge, round, dark, flat-floored craters, three of them with a canyon for a tail.
4. Dark = low, pale = high, mixed without a clean line.
5. Crater pairs in dark smudges.
6. Rugged pale poles.
7. Stone arches and the Armstrong memorial. **Unchecked: whether TPR's Mun still has them.**
8. The first landing: it looks flat, then the lander tips or slides.

Left out on purpose: stock's equal-sized dots, seas in a chain, patchwork lava, long rays, blue and brown.

Big craters in the stock map (lat, lon, read by eye): 14, -111; 64, -57; -40, -95; -10, -169; with canyon tails 4, -33 (north), 6, 60 (west),
-20, 135 (north). Pair: 19, 137 and 18, 146. The live Mun has low ground at all seven, and its maps correlate with stock's (height +0.65, colour +0.71).

## The map: `tools/procMun.py` [U: the shores "look good", 2026-12-23]
```
.venv/bin/python tools/procMun.py [--seed N] [--out F]     # 4096x2048 height, colour, lava mask -> logs/procMun/mun.npz; 45 s, needs the GPU
.venv/bin/python tools/renderBody.py Mun F WHAT            # -> WHAT.png beside F: sides, thumbs, compare, shine, slopes,
                                                           #    close LAT LON KM, ground LAT LON HEADING ALT
```
Two runs agree to 2 mm. The preview has cast shadows but no ground textures, and Parallax's light formula without Deferred: the live game's differs (`visuals.md`, "Gloss").

How it is made, oldest first (each step reads what the earlier ones left):
- Highlands, then old craters and great basins interleaved.
- **Shores** [U's idea: "a very jagged and uneven shore, like alaskan fjords ... on average water seems to blend into land, but it doesn't"]. Fjords are
  drowned valleys, and thin lava drowns valleys as water does; the Mun's were ploughed by basin ejecta, not cut by ice. `valleys` makes hills, then
  five sizes of steep-sided valleys running down to the basin, each feeding the next larger; then `flood`. Lava hides what it covers, so the edge is sharp.
- **Great dark craters** (`GREAT`, `TWINS`): stock's places are starting points, each moves to the nearest pale open ground. Lava fills them; up to
  four spill towards lower ground and cut a canyon whose bed only falls.
- Ridges, graben, rilles, domes; a little dust mixing (`garden`, a few km); young craters and rays; loose rock slides above 34 deg (`rockfall`).

| Seed 1 | new | stock | live (TPR) |
|---|---|---|---|
| dark / pale brightness (10th / 90th percentile) | 0.46 | 0.47 | 0.41 |
| saturation | 2.1 % | 1.6 % | 5.2 % |
| median brightness | 135 | 110 | 128 |
| under 5 deg / over 15 deg | 37 / 25 % | 39 / 12 % | 32 / 29 % |

Heights 4.0-20.6 km, as now; lava covers 22 %. Seeds 1, 3 and 4 give a sound Mun (seed 2 last seen two steps earlier).

**Places, seed 1** (lat, lon): canyons from the great craters at 6, 60 (182 km long, 3.9 km deep, runs west like stock's); -31, 158 (190 km);
44, -119 (113 km, 4.9 km deep); 60, -26 (97 km). Fjord coasts 10, 160 and 5, -20. The script prints all great craters. Any change in the order of
random draws moves them. **Unchecked: which longitude faces Kerbin** (assumed 0; if not, roll the maps).

**Weak spots:** pixel-wide spikes near the poles (see "The fine ground"); the pale land at 25, -20 between dark seas is the starkest place; golf
has no place yet.

### Learned by trying
- Coasts come from the lava level against real relief. Age is diffusion of height and colour between epochs, not a "freshness" factor per crater.
- "Too stark" came from hard straight borders and colour, not from the range of tones. Blotchy mixed borders left ghost patches and squiggles.
- Valleys must follow the basins, not every bowl (craters became daisies), stop on level ground (they met in stars) and vary along the coast (evenly
  spaced inlets made a gear wheel). Shore length and box-counting barely measure this, because smooth crater walls count too: judge by eye.
- Gullies wider than 7 km only in mountains: on a crater wall they look like a bottle cap.
- Rockfall must be a conserving flux that stops on gentle ground, or it blurs everything into cotton lumps. Slide first, then cut gullies.
- Height limits: sink whole highlands and shrink whole ranges; a plain soft limit planes the summits flat.
- Swirls opposite the last impact (real on the Moon) looked like noise: removed.
- When a pattern looks wrong, snapshot one patch after every build step. Two guesses at a cause were wrong before that.
- Equal marks everywhere make a pickleball: dark floors in every small crater, equal crater sizes, smooth land between holes.
- The 48-pixel `thumbs` show faults that the large globe hides; `slopes` catches land that is too smooth.

### Files (not in git)
`logs/procMun/`: `mun.npz` (now), `blotchy.npz` (before the fjords), `start.npz` (the liked version the user asked to go back to); pictures
`stockBlotchyFjords.png`, `closes.png`, `sides.png`, `shine.png`. Older code: `git show 78f0835:tools/procMun.py` (start), `72210ab:` (a rewrite the user
rejected: "looked a lot better at the start of the session").

## The fine ground: `tools/munpqs/` (offline prototype works, 2026-12-23; nothing in the game; user has not judged the look)
User: "we need to do custom cratered PQS first ... stop when you get a working offline prototype".
```
.venv/bin/python tools/munpqs/demo.py sheet | descent LAT LON HEADING | top LAT LON KM [SUN] | view LAT LON HEADING ALT_M [SUN]     # pictures -> logs/munpqs/
.venv/bin/python tools/munpqs/demo.py stats | seams | bench                                                                        # slopes and mean | continuity | cost
```
`craterLayer.h` is the layer (`fineQuad`: up to 256 vertices in, height and brightness to add out); `demo.cpp` / `demo.py` are the viewer and checks. It reads
`logs/procMun/mun.npz` (`MUN=file` for another) with a cubic B-spline, which also gives the slope.

**What it adds**, all of it below what the 767 m map holds:
- Craters 2.4 km to 38 m in six size classes, N(>D) = 0.07 D^-2 per km2 like the lunar highlands. The seas carry a tenth of that at 2 km and as many below
  about 150 m. Most are old and soft, few sharp, in clusters; few on steep walls; a young one buries the smaller ones under it. Fresh walls stand at about 34 deg.
- Rolling ground between them (without it: a pickleball), much weaker on lava. Faint straight chutes on steep slopes (`gullies` from `erosionNoise.md`).
- Brightness: pale young craters, about zero on average.

**How:** craters sit on a grid on each of the six cube faces, two places per cell, reach under half a cell, so 4 cells hold every crater that can touch a vertex.
For a small quad the craters are listed once and laid over all its vertices together; large quads ask per vertex. Both ways agree to 0.03 mm.

| | land | lava |
|---|---|---|
| height added: mean / rms | -0.2 / 17 m | +0.2 / 3.2 m |
| median slope over 17 m: map alone -> with layer | 11.8 -> 14.1 deg | 1.6 -> 2.6 deg |
| steepest 1 % | 35 -> 37 deg | 15 -> 20 deg |

The real Moon is flatter: 7.5 deg on land, 2.0 on lava over 17 m (from memory, no source found; the Hurst exponents 0.95 and 0.76 are from Rosenburg et al. 2011).
Our land is steep because of the map (`DEEPEN` 1.7), not the layer.

**Cost**, one core, C++ (gcc, AVX2), without the map lookup (about 50-70 ns, not vectorised): 102 ns per vertex on the finest quads (level 12), 195 at level 10,
540 at level 8, 1000 at level 4. Not measured in Burst or KSP.

**Against the game's own crater mod** (user: "Stock also has crater pqs, is this any better?"): `demo.py versus`, code in `stockCraters.h` (LAYER 2 = the live Mun, TPR's three
layers; 3 = stock's two, x2.5). Same map and rolling ground under all; only the craters differ. Pictures `logs/munpqs/versus_{tops,views}.png`.

| land | stock | live (TPR) | ours |
|---|---|---|---|
| widest crater of each layer | 15.7, 6.9 km | 3.5, 1.2, 0.8 km | 2.4 km down to 38 m, six classes |
| steepest 1 % over 17 m (map alone 35) | 46 deg | 65 deg | 37 deg |
| mean height added | -85 m | -48 m | -0.2 m |
| ns per vertex, one core | 440 | 660 | 102 (level 12), 195 (10), 540 (8), 1000 (4) |

The mod has one fresh bowl shape per layer (smaller ones are the same bowl cut higher up), and two that meet are cut along a straight line, because each vertex only knows its nearest
point. Limits of the comparison: algorithm from BurstPQS's source, but our C++ port, so its cost in the game may differ; its colours are left out; the wrapper that applies TPR's
`Muncratermap2.png` could not be read, so it is taken as a plain multiplier, 1 on land and 0 on lava. TPR tuned its numbers for its own map, not ours.

**Learned**
- Whether a crater exists must be decided at its own centre. Decided per vertex from noise, it cut craters in half along straight lines.
- Overlapping craters need a strict order. Two of equal age blended differently on each side of a cube edge and made 0.9 m steps.
- To tell a jump from a steep spot, shrink the step: over 1 cm a jump stays, a slope does not (`seams`).
- **The map's polar pixels are only metres wide and hold spikes** (steps of 60 deg and more). `even_poles` in `demo.py` smooths them above 60 deg latitude; **the export
  to the game must do the same.** `mun.npz` itself still has them.

**Weak spots:** from 60 m up the ground is soft, because vertices are 12.8 m apart (`maxLevel` 13 would halve that; textures and rocks help in game); lava near the
coasts is smooth between 200 m and 2 km; no crater chains or secondaries.

**Next, when the user likes the look:** the same code as a BurstPQS job in a PQSMod plugin, then the frame rate on a fast low pass (only when the user asks for a game test).
Facts: BurstPQS and KSPBurst are in the live game; the Mun's `maxLevel` is 12 (`TPR/KopernicusFiles/03-1_Mun.cfg`), 15 cells per quad side assumed. Unchecked: that the game's
quads each lie on one of our cube faces (else only the slow way runs). Open: whether the base map stays 4096 or goes to 8192-16384 wide (`procPlanets.md`).
