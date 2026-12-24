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

**Weak spots:** 767 m per pixel is blurry from the cockpit (the PQS layer's job); the pale land at 25, -20 between dark seas is the starkest place; golf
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

## Next: the custom PQS layer [P; user: "if you think it's good we can move onto custom PQS"] -- nothing built
- **Facts:** BurstPQS and KSPBurst are already in the live game. The Mun's PQS goes to `maxLevel` 12 (`TPR/KopernicusFiles/03-1_Mun.cfg`):
  785 km / 4096 / 15 cells (assumed) = about 13 m between vertices, against 767 m per map pixel.
- **It adds only what the map lacks** (below about 2 pixels) and averages zero, so orbit and ground agree:
  1. craters from about 2 km down to 40 m, same size law and shapes as `small_craters`, fewer on the younger lava;
  2. gullies on steep slopes (the kernel in `erosionNoise.md`);
  3. fine roughness, less on lava.
- It needs height, slope and lava mask per vertex.
- **Order:** (1) offline in C++, like `tools/erosion/`: ground pictures and ns per vertex; (2) the same code as a BurstPQS job in a plugin; (3) frame rate
  in game on a fast low pass, when the user asks for a game test.
- Open: whether the base map stays 4096 or goes to 8192-16384 wide (sizes in `procPlanets.md`).
