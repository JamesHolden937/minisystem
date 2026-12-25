# The procedural Mun

Installed in the live game since 2026-12-24 ("In the game", at the end). Rules for every body, map size and how orbit and ground must match: `procPlanets.md`.
[U] = the user's words or decision, [P] = Claude's proposal.

## Philosophy [U, 2026-12-23]
- "make it feel like the mun, but also feel real and believable ... keep the vibe, but make it believable".
- Everything must look logical, "not placed by noise". Less intimidating than the Moon (it is a first stop, not the end goal), but never "a grey
  pickleball" again.
- The live (TPR) Mun looks "fairly realistic" to the user; absolute layout is "not super important"; no "jnsq trap" (too different).
- Feature sizes: small ones real, large ones scaled down (`procPlanets.md`, "Size of features"). How close it gets: "Sizes and battering".
- Limits: heights no greater than TPR's (they are now a fifth lower); no near/far-side split or copied lunar layout.

## What the stock Mun is remembered for [P, the map was built on it]
1. Pure grey (1.6 % saturation).
2. Craters everywhere, also inside the dark areas.
3. A few huge, round, dark, flat-floored craters, three of them with a canyon for a tail.
4. Dark = low, pale = high, mixed without a clean line.
5. Crater pairs in dark smudges.
6. Rugged pale poles.
7. Stone arches and the Armstrong memorial. TPR's Mun keeps them, so ours does.
8. The first landing: it looks flat, then the lander tips or slides.

Left out on purpose: stock's equal-sized dots, seas in a chain, patchwork lava, blue and brown.

Big craters in the stock map (lat, lon, read by eye): 14, -111; 64, -57; -40, -95; -10, -169; with canyon tails 4, -33 (north), 6, 60 (west),
-20, 135 (north). Pair: 19, 137 and 18, 146. The live Mun has low ground at all seven, and its maps correlate with stock's (height +0.65, colour +0.71).

## The map: `tools/procMun.py` [U: the shores "look good", 2026-12-23]
```
.venv/bin/python tools/procMun.py [--seed N] [--battered 1|2|3] [--out F]     # height, colour, lava mask -> logs/procMun/mun.npz; 65 s, GPU. Defaults = the installed map
.venv/bin/python tools/renderBody.py Mun F WHAT            # -> WHAT.png beside F: sides, thumbs, compare, shine, slopes,
                                                           #    close LAT LON KM, ground LAT LON HEADING ALT
```
Two runs agree to 0.4 m within 80 degrees of latitude (the GPU adds in no fixed order); nearer the poles single pixels differ by up to 190 m, 0.3 % of the map's pixels by over 1 m (three runs, 2026-12-24). The preview has cast shadows but no ground textures, and Parallax's light formula without Deferred: the live game's differs (`visuals.md`, "Gloss").

How it is made, oldest first (each step reads what the earlier ones left):
- Broad swells, then great basins, worn craters (`BATTERED`) and old craters interleaved, with a little dust creep (`CREEP`) between the stages.
- **Highlands are craters on craters** [U, 2026-12-24: "The rugged highlands are too perlin noise like"]. The small relief used to be ridged noise; now none of it is. What makes it: 3.5-25 km
  craters worn soft, crowded in some places and open in others; ejecta swells pointing at the basin they came from; single hills round the basins (`hills`).
- **Mountain rings are cliffs** (`blocks`): separate blocks 25-70 km long in two rows, steep towards the basin, with a long back slope, as at Orientale.
- **Shores** [U's idea: "a very jagged and uneven shore, like alaskan fjords ... on average water seems to blend into land, but it doesn't"]. Fjords are
  drowned valleys, and thin lava drowns valleys as water does; the Mun's were ploughed by basin ejecta, not cut by ice. `valleys` makes hills, then
  five sizes of steep-sided valleys running down to the basin, each feeding the next larger; then `flood`. Lava hides what it covers, so the edge is sharp.
- **Great dark craters** (`GREAT`, `TWINS`): stock's places are starting points, each moves to the nearest pale open ground. Lava fills them; up to
  four spill towards lower ground and cut a canyon whose bed only falls.
- Ridges, graben, rilles, domes; a little dust mixing (`garden`, a few km); young craters and rays; loose rock slides above 34 deg (`rockfall`).

| Seed 1 | ours | stock | TPR |
|---|---|---|---|
| dark / pale brightness (10th / 90th percentile) | 0.50 | 0.47 | 0.41 |
| saturation | 2.0 % | 1.6 % | 5.2 % |
| median brightness | 122 | 110 | 128 |
| under 5 deg / over 15 deg | 32 / 26 % | 39 / 12 % | 32 / 29 % |

Heights 0.4-16.0 km (TPR 4.0-20.6), highest at 0.9, -5.6, under Kerbin; lava covers 14 %. Only seed 1 has been looked at.

**Places, seed 1** (lat, lon): great craters 16, -37; -4, 52; -4, -143; -13, 146; 14, -111; -39, -101; 63, -55; twins 23, 139. Ray crater -21, -34. Ringed basin -67, 10. Canyons: -4, -143 to 6, -167 (178 km long, 6.6 km deep); 16, -37 to 24, -64
(177 km, 4.2 km deep); -39, -101 to -32, -120; 63, -55 to 49, -69. Seas: `OCEAN` and `SEAS` in
`export.py`. The script prints great craters and canyons. The great craters, ray craters and battering each have their own generator, later additions draw from `Mun.extra`: so a change in one leaves
the others in place. A change of heights still moves the great craters, and then the names in `export.py`. Longitude 0 faces Kerbin.

**Weak spots:** pixel-wide spikes near the poles (see "The fine ground"); golf has no place yet.

### Learned by trying
- Coasts come from the lava level against real relief. Age is diffusion of height and colour between epochs, not a "freshness" factor per crater.
- "Too stark" came from hard straight borders and colour, not from the range of tones. Blotchy mixed borders left ghost patches and squiggles.
- Valleys must follow the basins, not every bowl (craters became daisies), stop on level ground (they met in stars) and vary along the coast (evenly
  spaced inlets made a gear wheel). Shore length and box-counting barely measure this, because smooth crater walls count too: judge by eye.
- Gullies wider than 7 km only in mountains: on a crater wall they look like a bottle cap.
- Rockfall must be a conserving flux that stops on gentle ground, or it blurs everything into cotton lumps. Slide first, then cut gullies.
- Height limits: sink whole highlands and shrink whole ranges; a plain soft limit planes the summits flat.
- Swirls and jumbled ground opposite the last impact (real on the Moon) looked like noise: both removed.
- Take the noise away and what was hidden under it shows: gullies on gentle ground looked like fingerprints. They now start at steeper slopes, and the smallest shore valleys are shallower.
- Whatever a step draws must end inside its patch. The ringed basin's ejecta did not: a cliff up to 400 m high ran along longitudes -63 and 146 (in the live game for a day). Look for straight steps
  along rows and columns after a change.
- When a pattern looks wrong, snapshot one patch after every build step. Two guesses at a cause were wrong before that.
- Equal marks everywhere make a pickleball: dark floors in every small crater, equal crater sizes, smooth land between holes.
- The 48-pixel `thumbs` show faults that the large globe hides; `slopes` catches land that is too smooth.

### Files (not in git)
`logs/procMun/`: `mun.npz` (now), `battered/2.npz` (third version, commit c0d5ab3), `bigFeatures.npz` (second version, 2026-12-24, commit 3a6be28), `noisyHighlands.npz` (first, until 2026-12-24), `blotchy.npz` (before the fjords), `start.npz` (the liked version the user asked to go back to); pictures
`stockBlotchyFjords.png`, `closes.png`, `sides.png`, `shine.png`. Older code: `git show 78f0835:tools/procMun.py` (start), `72210ab:` (a rewrite the user
rejected: "looked a lot better at the start of the session").

## Sizes and battering (2026-12-24, third and fourth version; the fourth is installed)
User: "I feel like in general our mun feels not battered enough, but would battering it too much make it not mun?" Three strengths were put beside stock's; the user picked the middle one:
"get #2 into my game". Maps and pictures: `logs/procMun/battered/{1,2,3}.npz`, `globes.png`, `close.png`.

| rms relief (m) by width | <3 km | <6 | <12 | <24 | <48 | <96 | median slope, 700 m | highest |
|---|---|---|---|---|---|---|---|---|
| real Moon | 31 | 48 | 93 | 155 | 232 | 303 | 4.1 deg | |
| second version | 49 | 80 | 159 | 260 | 354 | 417 | 7.1 | 20.4 km |
| 1 | 46 | 72 | 133 | 198 | 252 | 305 | 6.2 | 14.1 km |
| **2, third version** | 52 | 81 | 146 | 211 | 258 | 310 | 7.7 | 14.1 km |
| 3 | 60 | 91 | 161 | 224 | 260 | 305 | 9.6 | 14.2 km |
| **2, relief raised, installed** | 51 | 79 | 147 | 224 | 291 | 359 | 7.9 | 16.0 km |
| TPR | 80 | 109 | 184 | 257 | 317 | 358 | 9.6 | 20.6 km |
| stock x2.5 | 51 | 68 | 115 | 172 | 261 | 399 | 6.9 | 17.6 km |

- **Sizes:** crater depth 1.05 x lunar (`DEEPEN`; 1.7 in the second version, 1.2 in the third), 40 extra big craters instead of 150 (`BIG`), worn ones up to 25 km instead of 60, basins and shores a third smaller (`BASIN`). The great dark
  craters keep their size [P]: they carry most of the Mun's look and count as large features. Lowest ground 400 m, median 7.0 km.
- **Separate round seas:** the great basins keep apart. Before, they merged into one ocean on the side facing Kerbin, which looked like the real Moon, not the Mun. Lava covers 14 %.
- **Battering** (`BATTERED`): worn craters under the seas' age, later ones on land and on lava, and hits on each great crater's rim and floor.
- **Dark floors** (`SPECKLE`): stock looks spotted from afar because its small craters are dark. Craters of one grey do not show from orbit, however many there are. Most floors stay near the
  ground's grey and a few are dark, so that it is no pickleball.
- **Ray craters** [U: "the TPR mun has those really bright spots, ours has none, should we add those?"]: one of 46 km at -21, -34 in the sea facing Kerbin, three of 21-31 km, 45 small ones. The first map
  had some, but the cap on pale ground hid them: rays now go on after the cap (`glow`).
- **Relief a bit over real** (`procPlanets.md`): the third version stood 1.7 x the Moon at 3 km wide but only 1.0 at 96 km. `RELIEF` 1.3 raises basins, mountain rings, great craters' rims and craters over
  30 km; small craters got shallower to keep the slopes. Now 1.65 x at 3 km falling to 1.2 x at 96 km; narrow relief comes from the number of craters the user chose, not from their depth.
  Tried: `RELIEF` 1.5 or `DEEPEN` 1.2 put 29 % of the ground over 15 deg instead of 24 %. Great craters with floors 1.3 x deeper cut a canyon 7.5 km deep, so only their rims are raised.

## The fine ground: `tools/munpqs/` (2026-12-24; user has not judged the look)
User: "we need to do custom cratered PQS first ... stop when you get a working offline prototype".
```
.venv/bin/python tools/munpqs/demo.py sheet | descent LAT LON HEADING | top LAT LON KM [SUN] | view LAT LON HEADING ALT_M [SUN]     # pictures -> logs/munpqs/
.venv/bin/python tools/munpqs/demo.py stats | seams | bench                                                                        # slopes and mean | continuity | cost
```
`craterLayer.h` is the layer (`fineQuad`: up to 256 vertices in, height and brightness to add out); `demo.cpp` / `demo.py` are the viewer and checks. It reads
`logs/procMun/mun.npz` (`MUN=file` for another) with a cubic B-spline, which also gives the slope.

**What it adds**, all of it below what the 767 m map holds:
- Craters 2.4 km to 38 m in six size classes, N(>D) = 0.07 D^-2 per km2 like the lunar highlands, times 1.5 on land and 0.5 on lava at 2 km (`LAND`, `SEA`: more battered than the Moon, to
  carry on from the map's craters), equal below about 150 m. Most are old and soft, few sharp, in clusters; few on steep walls; a young one buries the smaller ones under it. Fresh walls stand at about 34 deg.
- Rolling ground between them (without it: a pickleball), much weaker on lava. Faint straight chutes on steep slopes (`gullies` from `erosionNoise.md`).
- Brightness: pale young craters, about zero on average.
- On lava (user: "Is there anything other than craters you should add to the pqs? If so add it"): wrinkle ridges; low, lobed edges of old flows, 8 to 13 m high; everywhere on gentle ground a few
  straight grooves 42 m deep. Ledges on steep walls were tried and dropped: with the chutes they made a net.

**How:** craters sit on a grid on each of the six cube faces, two places per cell, reach under half a cell, so 4 cells hold every crater that can touch a vertex.
For a small quad the craters are listed once and laid over all its vertices together; large quads ask per vertex. Both ways agree to 0.03 mm.

| | land | lava |
|---|---|---|
| height added: mean / rms | -1.3 / 22 m | -0.1 / 13 m |
| median slope over 17 m: map alone -> with layer | 9.5 -> 12.0 deg | 1.4 -> 3.3 deg |
| steepest 1 % | 31 -> 34 deg | 25 -> 27 deg |

The real Moon is flatter: 7.5 deg on land, 2.0 on lava over 17 m (from memory, no source found; the Hurst exponents 0.95 and 0.76 are from Rosenburg et al. 2011).
Our land is steeper because of the map's battering, not the layer.

**Cost**, one core, C++ (gcc, AVX2), without the map lookup (about 50-70 ns, not vectorised): 116 ns per vertex on the finest quads (level 12), 223 at level 10,
590 at level 8, 1040 at level 4. The game's DLL is built with clang, which is slower: 237, 323, 644, 1093 ns, and 86 for the map.

**Against the game's own crater mod** (user: "Stock also has crater pqs, is this any better?"): `demo.py versus`, code in `stockCraters.h` (LAYER 2 = the live Mun, TPR's three
layers; 3 = stock's two, x2.5). Same map and rolling ground under all; only the craters differ. Measured on the second version. Pictures `logs/munpqs/versus_{tops,views}.png`.

| land | stock | live (TPR) | ours |
|---|---|---|---|
| widest crater of each layer | 15.7, 6.9 km | 3.5, 1.2, 0.8 km | 2.4 km down to 38 m, six classes |
| steepest 1 % over 17 m (map alone 35) | 46 deg | 65 deg | 37 deg |
| mean height added | -85 m | -48 m | -0.2 m |
| ns per vertex, one core | 440 | 660 | 116 (level 12), 223 (10), 590 (8), 1040 (4) |

The mod has one fresh bowl shape per layer (smaller ones are the same bowl cut higher up), and two that meet are cut along a straight line, because each vertex only knows its nearest
point. Limits of the comparison: algorithm from BurstPQS's source, but our C++ port, so its cost in the game may differ; its colours are left out; the wrapper that applies TPR's
`Muncratermap2.png` could not be read, so it is taken as a plain multiplier, 1 on land and 0 on lava. TPR tuned its numbers for its own map, not ours.

**Learned**
- Whether a crater exists must be decided at its own centre. Decided per vertex from noise, it cut craters in half along straight lines.
- Overlapping craters need a strict order. Two of equal age blended differently on each side of a cube edge and made 0.9 m steps.
- A form whose width can shrink to zero makes a cliff: where two noises peaked, a flow edge stood 8 m high over 0.5 m. Bound the width (`seams` found it).
- Flow edges of one height and width look like roads: vary both.
- To tell a jump from a steep spot, shrink the step: over 1 cm a jump stays, a slope does not (`seams`).
- **The map's polar pixels are only metres wide and hold spikes** (steps of 60 deg and more). `even_poles` in `demo.py` smooths them above 60 deg latitude, for the viewer and the
  game alike. `mun.npz` itself still has them.

**Weak spots:** from 60 m up the ground is soft in the viewer, whose vertices are 12.8 m apart. The game's were about 100 m apart until level 12 went in ("Mesh level"), so it showed no crater under some 300 m; lava near the
coasts is smooth between 200 m and 2 km; no crater chains or secondaries.

## In the game (2026-12-24; fourth version installed live; the user has not said how it looks yet)
```
tools/munpqs/plugin/build.sh                               # munGround.dll (clang, lld) and MiniSystemMunGround.dll (csc)
tools/munpqs/plugin/night/build.sh                         # night.bundle, the night-shadow shader: Unity 2019.4.18f1, 25 s
.venv/bin/python tools/munpqs/plugin/testDll.py            # the DLL under Wine against the viewer: must agree to 5 cm (it gives 1 cm)
.venv/bin/python tools/munpqs/export.py [--cfg]            # maps and MiniSystemMun.cfg, 15 s; --cfg = only the config
~/krpcLab/.venv/bin/python tools/farm/munTour.py heights | globe OUT LON.. | ground OUT NAME LAT LON HEADING SUN | low LABEL | night OUT LABEL KM..     # on kscale1; that venv has krpc
.venv/bin/python tools/farm/flicker.py OUT                  # after `night`: which pixels change from picture to picture
```
- **How:** no Burst port. The viewer's own C++ (`munMap.h`, `craterLayer.h`) is compiled to a Windows DLL, which BurstPQS's worker threads call once per quad (`MunGround.cs`) and the
  game calls point by point for everything else. `ground.bin` (48 MB) holds height, colour and lava. The orbit maps are the same ground averaged over 5 x 5 points a pixel.
- `MiniSystemMun.cfg` takes TPR's Mun mods out and puts `MunGround` in. **Undo: delete that one file from the game.** It needs its own `cacheFile`.
- **Checked on kscale1:** game heights = offline heights over 2000 points (largest gap 4 mm); no errors of ours in the log; 60 s at 883 m/s, 18 km above the ground: at the 60 Hz cap; so was one landing
  spot among rocks, and the only slow frames were in the 5 s after a load (up to 1.9 s). First version only: a probe landed at six kinds of place, both seas and a pole included, and biomes matched the seas. TPR's Mun was not timed.
- TPR's Mun ran without BurstPQS (it does not know `VoronoiCratersRegional`), so its terrain was built on the main thread. Ours runs with it.
- Longitude 0 faces Kerbin (`initialRotation` 277.4; TPR's 230 gives 47). Libration about 1 deg in longitude, 20 in latitude.
- **Rocks:** Parallax puts none above `maxAltitude`, 10 km. That was 40 % of the second version's ground and is 98 % of the lower one; `MiniSystemMun.cfg` raises it to 20 km, so now all of it.
  Walls too steep for them stay bare.
- Biomes keep TPR's 21 names, so science definitions still work. Names of seas and craters: `OCEAN`, `SEAS` in `export.py`.
- **Not checked:** the arches, monoliths and memorial (KSP sets them on the surface; Monolith01 and the UFO now stand on slopes of about 30 deg), the jump from orbit view to ground on the way
  down, a landing with a real craft, map view.

**Faults found on the way**
- Stock's `VertexHeightNoiseVertHeight` (up to 400 m) survives TPR's template. It put the ground 80 m too high on average. Removed for our Mun.
- **Parallax adds the orbit height map onto the orbit mesh, along the mesh's normals.** Kopernicus's mesh already has the heights, so relief showed twice (limb 379 px, 368 expected) and the
  surface split open at longitude 90, where the map's edges meet. `sphericalModel = True` fixes both. The other bodies still have this: `visuals.md`.
- `procMun.py` cut long lava flows off along a meridian (their patch was smaller than their reach): fixed, colours only, heights unchanged.

**Night side** [U: "there's some flickering on the night side sometimes"]
- KSP's shadows end a few km from the camera. Beyond that, slopes facing the Sun were lit up to about 34 deg past the edge of night, right through the Mun, and glittered as the craft moved.
- `NightShadow` (in `MunGround.cs`, shader in `plugin/night/`) multiplies the Mun's own shadow into the Sun's shadow mask (`LightEvent.AfterScreenspaceMask`). High ground keeps the Sun longer, by the
  dip of the horizon. Only at the Mun and only for the ground up close; from about 65 km up the orbit view takes over, which was as steady as TPR's.
- Pixels changing from picture to picture, Sun 15 deg below the horizon: 25 km up 0.42-0.50 % -> 0.19-0.24 %, 66 km up 0.60-0.76 % -> 0.27-0.33 %. What is left is the stars. Third and fourth version: 0.21-0.27 % and 0.27-0.39 %.
- TPR's bodies have the same gap in principle; not looked at.

**GPU memory** [U: "I swear vram usage went up"]: not from the Mun. kscale1 at six spots: 9.8-10.1 GB with ours, 10.2-10.3 GB with TPR's; no growth over repeated loads. Orbit maps have the same size and
format; `ground.bin` sits in main memory. The live game itself went to 1.13.1-alpha.10 the same day; whether that costs memory was not measured.

**Mesh level** (2026-12-24; user, after calling the ground flat and boring from close up: "test to see whether higher terrain mesh detail impacts frame time")
- **Installed live at level 12** [U: "just install it"]: `LEVEL` in `export.py`, as Kopernicus `Preset` nodes (all three presets; in memory only, `settings.cfg` keeps stock's values) and `spawnChance` / 4 per level.
- **Before that the Mun ran at level 9, not the 12 in TPR's config**, in the live game too: vertices 85-136 m apart (measured on the mesh). The terrain preset in `settings.cfg` (`TERRAIN`, High, Mun,
  `maxSubdivision = 9`) overrides `maxLevel` when the body starts; Kerbin runs at 10. So most of the fine ground never reaches the screen. Each level halves the spacing.
- Median frame, ms, uncapped, 3200x1800, UI hidden, rocks per km2 as now, mean of two runs (there and back, they agree to 0.1 landed, 0.3 flying):

| level | 9 (before) | 11 | 12 (now) | 13 |
|---|---|---|---|---|
| vertex spacing, sea | 117 m | 29 | 15 | 7 |
| landed, sea -17, -25 | 6.1 | 6.5 | 6.9 | 7.2 |
| landed, highland -28.19, -126.91 | 6.5 | 6.8 | 7.0 | 7.1 |
| flying 500 m up at 170 m/s, highland 12, 100 | 6.2 | 6.4 | 6.5 | 6.6 |
| landed, sea, rocks left to multiply | 6.1 | 6.7 | 8.6 | - |

- At 1600x900 the sea goes from 3.4 to 3.6 ms (9 to 13). 99 % of frames under 10 ms everywhere, no added stutter in flight. 4K not run: the farm wants 16.5 GB of GPU memory for it.
- **Rocks:** Parallax puts a fixed number on each finest quad, so each level makes them 4x as dense; at 12 the sea is paved with boulders. Divide `spawnChance` by 4 per level to keep them as now.
- Finer quads exist only near the craft (level 10 within 7.8 km, 12 within 2 km, 13 within 1 km), and BurstPQS lowers the level above about 500 m/s.
- A craft landed before the change is set on the new ground by the game: a vessel saves the level (`PQSMax`), and a different one makes it re-seat. Seen once, on mini0: up 1.4 m, turned 6 deg, whole.
- Not checked: rocks with the config's own `spawnChance` (only the same factor at run time), many-part craft, memory over a long session.
- Tool: `tools/farm/meshLevel.py` with `MeshLevel.cs` (switches the level in flight). Pictures and raw numbers: `logs/meshLevel/`. In `results.jsonl` the first `sea`, `land`, `flyland`, `seaRocks`, `land2` run of level 9
  has the UI on (1 ms more), and so has all of `sea4k`, which ran at 1600x900 despite its name; in `land` and `land2` the camera stood inside a hill.

Open: the base map stays 4096 wide.
