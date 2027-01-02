# The ground close up: our own shader instead of Parallax's (Kerbin first)

Asked 2026-12-30: "finish kerbin first, throughly, as a proof of concept"; better ground close up; "a completely procedural high quality shader"; "should we make ground where there is grass scatter brown instead of green?"
**State:** rock, cliffs, meadow, thick grass, far grassland and snow work in the test copy `~/KSP-RT`. **Installed in the live game 2027-01-01** for the user to test (release build, boot checked in the test copy). Undo: delete `Plugins/MiniSystemGround.dll` and `PluginData/Ground/`. The user's verdict on the last round (snow, edges, grassland) is open.

## How it works now
- **Who draws what:** `MiniSystemGround.dll` puts our shader on Parallax's tiles: Kerbin, in flight, camera under 30 km; else Parallax's material is back. Parallax still cuts the tiles and draws its other plants; its two grasses are left out.
- **What lies where** is worked out for each pixel from slope, height, the map's colour (mesh, a point every 38 m) and live noise, not from a mask. Where grass may stand comes from `KerbinPlants`, in the mesh colour's alpha.
- **Pictures** (ours, made by sums, `make.cpp`), each laid out in hexagons so that nothing repeats:

  | Picture | Width | Used |
  |---|---|---|
  | rock | 4 m | rock close up; its grain again at a 7th |
  | cliff | 64 m, and x 6 far off | all steep rock |
  | meadow | 2 m | soil and dead stems under the grass |
  | turf | 32 m, and x 7 far off | grassland where no blades stand |
  | `lines.png` | the planet | r: snow line, g: tree line, 16 m a step |

- **Live sums:** channels (`Gully`), great beds, patches of 4 to 200 m (`Patches`), how rocky (`Rocky`, `Bare`), snow. **`Rocky` is shared by the ground, its bumps and the sown grass: change it in `Common.cginc` only**, or blades stand on rock.
- **Grass:** `Tiles.compute` sows tufts to 200 m, thinning out from 120 m; `Grass.shader` draws them. It stands still in the wind.
- **Bumps** reach 125 m and are flat under the 16 lowest parts of craft and kerbals (`Feet`), which stand on the game's own ground.
- **Patterns** are exact far from the origin: whole cells and rest are worked out in doubles, from a fixed net of 5 deg (`Frame`).

## Settings, not kinds (2026-12-31, asked: "don't make it material types, but changed params ... so it can blend slowly")
One rock, one meadow, one turf and one grass everywhere; the place only sets them. `Kinds()` in `Common.cginc` reads `params.png` (written by `lines.py`; 2048 x 1024, 4.6 km a pixel, so kinds run into each other over kilometres): dry, wet, cold (tundra weight), badlands; chalk is `lines.png` b.

| Setting | What it changes |
|---|---|
| dry | grass thinner and shorter, more bare earth and pale litter, stronger tussocks |
| wet (not where dry) | grass taller, ground darker and a little glossy |
| cold | grass thinner and shorter, grey-green lichen, some rust |
| badlands | rock takes the map's red, beds strongly coloured, gravelly bare ground |
| chalk | rock takes the map's pale colour, faint beds |
| bare ground (no grass) | sand where very dry or below 4-9 m (fine grain, ripples 32 cm apart by live waves, dark wet rim at the water), else gravelly |

Seen in `logs/ground/game/settings.jpg` (Parallax, before, new; views `straw dunes bad cold wet desert`, `shore` in `try.py`). Cost: .5 ms on grass, none in the desert.
Not checked: a badlands wall or chalk cliff close up, a real beach at the water, a walk across a border between settings, craft on sand.

## Upland moor (2027-01-01, asked: highlands like Scotland, with rock outcrops)
`Moor()` in `Common.cginc`: whole from 800 m, none below 350 m; not where dry, cold or badlands. So highlands and mountains, not lowland grass.
- **Colours** (`MoorPatches`, `MoorTint`; ground and blades): straw and olive grass, heather, rust, dark peat, soft patches some 50 to 800 m. Heather and peat blades 45 % shorter.
- **Crags** (`Crag`): live noise 170, 70 and 13 m, sooner on slopes; grey, no grass, edges drawn raised. Not collidable. No new noise patterns: they reuse 0, 1, 2, 3, 4, 6, 9, 10, so heather and rust must not use the crags' 4, or every crag gets a ring.
- **From above, all grassland:** the turf picture's colour and contrast weaken from 25 to 160 m (the speckle).
- **Cost** (highlands, sun 45): ours against Parallax 8.1 / 7.0 ms at 1.7 m, 6.8 / 6.7 from 220 m; 113 / 120 fps close.
- **Seen:** `logs/ground/highlands_moor{,_close}.jpg`, `img/groundBiomes/`; view `crag` in `biomes.json`. Not checked: motion, the 350-800 m edge from close by, craft on a crag, low sun. The user's verdict open.
- **A trap found:** `pictures.bundle` in the test copy was older than `lines.png`'s ice channel: all ground came out as snow. After `lines.py`, run `build.sh pictures`.
- Mountains at 1800 m have no snow (line there 3950 m); older pictures that show some read a freed snow-line map.

## Files (`tools/ground/`)
| File | What |
|---|---|
| `make.cpp`, `pack.py [N]` | the pictures and `meta.txt` -> `logs/ground/` (not in git; make them anew, 2048 is the default) |
| `lines.py` | snow and tree lines and the settings map out of `ground.bin`; again when Kerbin's map changes |
| `game/Ground.shader`, `Bend.cginc`, `Common.cginc` | the ground; its bumps; what ground, grass and sowing share |
| `game/Grass.shader`, `Tiles.compute` | the blades; where they stand |
| `game/MiniSystemGround.cs`, `Build.cs`, `build.sh` | the plugin; Unity's part of the build; the build |
| `game/try.py` | the test copy: boot, start, stop, reload, `shoot`, `time`; places to look at in `VIEWS` |
| `game/find.py LAT LON KM` | sunlit walls for `VIEWS` |
| `game/move.py VIEW M_PER_S`, `land.py LAT LON NAME`, `kerbal.py` | smearing in flight; the shuttle set down; the small craft or a kerbal on meadow and rock |
| `game/sheet.sh`, `sheet3.sh` | pictures side by side; today, before, new |
| the rest of `tools/ground/` | the old test scene, frozen (end of this file) |

## Working on it
1. Pictures: `pack.py`, `lines.py`. Build: `OUT=~/KSP-RT/GameData/MiniSystem TUNE=1 game/build.sh [shaders] [pictures] [plugin]`. Without `TUNE=1` the plugin has no test commands.
2. `try.py boot`, `try.py start` (2 min). A changed shader: `try.py reload`. Changed pictures or plugin: `try.py stop` before the build, then boot again.
3. `try.py shoot x6000:55 m2:45 -- now ours` (number: height of the sun; `now` = Parallax). For `sheet3.sh`: copy `VIEW_new.png` to `VIEW_last.png` before a change, `VIEW_ours.png` to `VIEW_new.png` after it.
4. `TURNS=3 try.py time VIEW .. -- now ours`: some 35 s a view; look at frames a second too, not only GPU ms.
5. Fits a call of 2 min: 6 views with both options, or 3 timed. `try.py stop` at the end.

**To install live** (the user's yes, game closed, backup): build with `OUT=$PWD/GameData/MiniSystem` and **without** `TUNE`, copy as `CLAUDE.md` says, add a row to `README.md`. New files: `Plugins/MiniSystemGround.dll`, `PluginData/Ground/{ground,pictures}.bundle` (39 MB). To undo: take these three away.

## Open
- **Next, the user's choice** (asked 2026-12-30): real rock outcrops with collision, 3 to 20 m, which break up the smooth outlines; or the 14 grounds still missing (below), which are plain map colour until then.
- **Weak:** outlines of mountains are smooth, since relief is mostly drawn; small flowers are half hidden by the turf from 30 m up; hairs in places on steep rock close up; patterns jump every 90 km or more in low flight.
- **Cost:** in mountains frames a second fall by 7 to 12 % though the card is not fully busy; cause not looked for.
- **Not checked:** the newest version from 28 km up, and with craft and kerbals on turf; a kerbal's feet on rock; a rover driving, a kerbal walking; sunrise and sunset; the reflection probe; a long flight; other mods' cameras; boot with the live game's settings.
- **Later:** wind in the grass; the space center's lawns (a Parallax shader of their own, `ParallaxKSCTerrain`) must match our meadow.

## Traps
- `Graphics.DrawMeshInstancedIndirect` took **9 ms** for 6,000 tufts, whatever was in them (about 1.4 us each, even with every vertex thrown away); the same through `DrawProceduralIndirect` and a buffer of corners .9 ms, in one draw or many. Cause not known.
- The Deferred mod adds the sky's light itself: a shader that adds its own (`_Sky` = 1) glows in storms and at night.
- A picture laid flat on a steep bump is drawn out into hairs: it is laid on again from the bump's own side (`side` in the fragment).
- Shader values not declared in `Properties` are lost when the bundle is reloaded in the running game: black ground.
- **Parallax in coarse blocks close up** (every Parallax picture before 2026-12-31 taken after a jump was wrong; not a loading fault): the game adds up how far the floating origin has moved (`FloatingOrigin.TerrainShaderOffset`) and Parallax lays its pictures by it, so after far jumps the numbers lose precision. `Ground.cam` now resets it. The game resets it only high up, so a long low flight in the live game probably shows the same (not tried).
- The test craft must be let go about 2.7 m up (`kerbal.py`); crashes kill the test save's pilots, and then nothing can be launched.
- GLSL and HLSL words and Unity's own names clash: `flat`, and `g0` to `g3` (the outputs), are taken in `Ground.shader`.
- Stop the test copy before building the plugin (overwriting its DLL in use was never tried). Shaders and pictures were built while it ran, without harm.
- Light differs between shots, since clouds move: compare brightness by several views, never by one.
- Snow tied to one threshold leaves holes in flat white ground (brown spots in polar ice): look at `ice` after every change to snow.

## Grounds Kerbin needs (superseded by "Settings, not kinds": no new pictures). The first list: 16, two made (cliff and turf are further pictures of these two; checked against `kerbinMap.h`, `look()`, 2026-12-30) [P]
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

## How it came about, with measurements
### What Parallax does today (its shader source on GitHub, "All Rights Reserved": read, never copy)
- Four grounds, chosen by height and slope only: low (sand, to 7 m with our settings), mid (grass, to 2500-3500 m), high (rubble), steep. No biome, no mask. A desert at 300 m is the grass picture in yellow.
- Colour comes from the mesh, a point every 38 m. Pictures double in size with distance (17 m wide at 3 m, 270 m at 70 m), nothing hides repeats. Real bumps fade out by 30 m. No motion vectors (ours: `tools/planetMotion/`).
- Grass: 5 m patches of a few large blades, 0.025 and 0.015 patches a m2: a handful of blades a m2, to 320 and 400 m. No loose stones on Kerbin.

### Decided in the test scene: small things from pictures we make ourselves, large ones live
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

### First try in the game (2026-12-30)
Rock, meadow and thick grass, real light, 4K with DLSS 50 %.
- **GPU ms a frame, whole game, today / ours:** meadow 11.4 / 11.6; meadow from 30 m 10.6 / 10.3; cliff 9.5 / 9.7; cliff from 30 m 9.8 / 10.2; space center in a storm 10.4 / 10.4. From `nvidia-smi` load x frame time: differences under .5 mean nothing. Graphics memory the same (Parallax's pictures are still loaded).
- **Checked by eye:** near, 30 m, 300 m, 28 km (no visible change-over), storm, edge of the space center, camera at 8 m/s (no smearing), a small craft standing on meadow and lying on rock, a kerbal lying on the meadow (none sinks or floats: ground stays flat under the 16 lowest parts).
- **Brightness** within about 10 % of today's (meadow close up 15 to 20 % darker: brown between the blades), so orbit map and canopy still fit.

### Large structure of the rock (2026-12-30, asked: "Our rock seems to lack large scale structure")
Before: the 4 m picture enlarged 11 and 121 times, so every size showed the same lumps, and beds of at most 5 m. Now:
- **A picture of its own for cliffs** (`make.cpp`, `cliff()`): 64 m wide, 3 cm a point; buttresses, chimneys (at most 2 m deep, deeper ones were black holes), beds broken by faults, joints, slabs in three leaning sets, rubble on ledges, stains below them. Drawn at twice the size and averaged, or its edges are stair steps. Far off it lies on itself 6 times as large; within 3 m the rock's grain comes once more at a 7th of its size.
- **Splotches from far** (first flight, `logs/firstflight/3.webp`; found by switching terms off at one view, 3 km up, 15 to 25 km off): the x 6 picture's slopes and colour, lit, lying any way round; not `Patches`, channels or beds. The user likes the roughness and wants it coherent: fading it out was rejected, and even ribs and beds were "so perfect it feels artificial". **Picked: C** (`WILD` 1.5, `RIBS` .65, `CALM` .1, above `Rock()`): the large picture almost in full, and from 1.5 to 5 m a pixel a loose grain of ribs down the fall line (`Gully`, warped, dying out, branching) and warped patchy beds. Pictures `logs/firstflight/wild_*_{orig,A,B,C}.png`; A .6/1/.75, B 1/.8/.4.
- **Channels by live sums** (`Gully`): waves across the slope, 204, 68 and 19 m apart, smaller ones run into larger; stains 3 m apart. Each size goes before it gets narrower than some 11 pixels, or mountains look combed. Great beds 27 and 8 m thick, here and there.
- **Only drawn, hardly raised:** mesh bent by a 5th of the picture's height at most, and only its forms over 2.5 m (`Least`): steeper steps gave saw teeth and hairs, and feet and wheels stand on the game's flat ground anyway. So outlines are still smooth: that needs real rocks with collision (offered, 3 to 20 m, not built).
- **A fault cured:** `pack.py` gave the up-down slope of all our pictures the wrong sign (row 0 of a picture is the top, v = 0 the bottom), so ledges were lit upside down.
- **GPU ms a frame, today / ours, three turns:** eye level 9.6 / 10.5; 7 m up 10.0 / 11.0; 30 m 10.3 / 10.6; wall at 300 m 11.3 / 11.2; at 1.2 km 11.1 / 10.4; valley 12.9 / 12.6. So about .9 ms close to rock, nothing further off. Pictures on disk 19 -> 28 MB.
- **Brightness** (green) against today's: within 13 % in eight of nine views, a little warmer; 7 m up a slope in slanting light 40 % darker.
- **Checked by eye:** nine views (`rock_{close,medium,mountain}.jpg`: today, before, new), camera at 30 m/s along a wall (no smearing), small craft lying on rock.

### Snow, edge of grass and rock, grassland (2026-12-30, asked: "why did it revert to the old, altitude cutoff? Also the grass looks a little flat, and the cut from grass to rock seems unnatural")
- **Why the snow line was back:** the map turns white at one height (`kerbinMap.h`: 2900 m as plants feel it, some noise), and snow on rock had been tied to that white alone.
- **Snow now** (`Ground.shader`, `snow`): height above the local snow line, less steepness, plus depth of the channels, ledges and patches. Steep faces and ribs stay bare above the line; below it snow reaches down the channels, thinning out. Local snow and tree lines come from the map file: `lines.py` -> `lines.png` (r, g; 16 m a step). Flat white ground (polar ice) stays whole. Near snow is held to .8-.9, or it burns out; from 4 to 20 km it goes over to the map's brighter white.
- **Edge of grass and rock:** one number for "how rocky" (`Rocky`, `Bare`), shared by ground, bumps and sown tufts; it wanders by some 15 deg of slope in patches, rock stands out on ribs, turf climbs in channels and on ledges up to 900 m above the tree line, thin stony turf between.
- **Grassland where no blades stand:** a picture of its own (`turf()`: 32 m, tussocks, hollows, dry, lush and bare spots), again 7 times as large further off, at .6 of its strength (at full strength it looks like crumpled leather); weak channels on slopes. Tufts differ more in size and colour, darker at the foot.
- **Patterns stand on a fixed net** (5 deg) and are looked up anew on every descent below 30 km: before, they hung on where a flight had come in, so channels and snow of a mountain changed between flights. Checked: same rock reached from two sides, same picture. They still jump every 90 km or more in low flight.
- **GPU ms a frame, today / ours (mean of three turns):** meadow 12.2 / 12.5; from 30 m 11.4 / 11.3; from 300 m 10.9 / 11.1; rock at eye level 10.3 / 11.3; 7 m up 10.8 / 11.7; snow 12.4 / 13.2; valley 12.9 / 12.8; 12 km view 13.1 / 13.0. **Frames a second fall more than that in mountains:** 80 -> 73, 75 -> 69, 68 -> 62, 70 -> 65, 72 -> 63 at 12 km; the card is then only 76 to 90 % busy, so something else waits; cause not looked for. Pictures on disk 28 -> 39 MB.
- **Brightness** (green) against today's: far views 1.03 to 1.17 (snow), 300 m 1.0, storm 1.0, 30 m .86, meadow at eye level .72 with clouds moving between the shots.
- **Checked by eye:** `snow_grass_far.jpg`, `grass_near.jpg`, close to snow, polar ice, storm, border of grass and rock from 60 m, 30 m/s past snow (no smearing).

### The snow line wanders (2026-12-31, asked: "the snow line looks pretty even on the mountains, should we make it wander a little?")
- **Why it was level:** within 500 m of the line the shader snapped to the map's white (snow always above it, never below), and the map's white sits at one height. Also, with our snow off the map's pale white still came through the ground colour, so far ridges kept the old line.
- **Now** (`Ground.shader`, `Wander`; in units of 900 m): noise 2.6 km and 800 m wide (.55, .25; spread about 150 m) plus slopes facing the pole lower, facing the equator higher (.30 x north part of the normal, full from 5 deg latitude). Within 500 m of the line only height + `Wander` decide; further off the map's white, as before. Where `Wander` is high snow also clings to steeper faces (`hold`, `lie`), or the lower edge would stay the level top of a wall. The map's own white (`pale`, from 1.5 km below the line up) is replaced by our ground wherever our snow is absent. Two patterns more in the plugin (9, 10), so `_GrI`/`_GrF` hold 11.
- **Test switch:** `Ground.set old=1` (`try.py ... -- ours+old ours`) gives the line as before, for shots in the same light; nothing sets it outside tests.
- **Seen:** `snowline_far.jpg` (before, strong, gentler), `snowline_far2.jpg` (before, gentler without the map's white), `snowline_near.jpg`. Snow runs down shaded flanks in tongues, bare elsewhere. Polar ice whole. Close to snow a little more rock. Brightness x6000 1.21, x12000 and w6000 1.05, near snow .93.
- **Cost:** none measurable (x6000 16.05 / 16.16 ms, x12000 16.39 / 16.42; fps equal).
- **Left:** where a ridge is a plateau over a wall (x6000), the cap's lower edge is still the wall's level top: the plateau is far above the line. At the 30 km switch to Parallax the line jumps by up to some 300 m, since Parallax and the orbit view draw the map's line. Not checked: the 30 km switch itself.

### The ice sheets (2026-12-31, asked: "we really need to work on our ice shelves ... realism, but ... extremely dull, and we don't want that")
Meant as Antarctic shelves and caps (flat, snow, a wall at the sea), not Greenland's or Iceland's cracked valley glaciers.
- **Brown ice** was the light, not the albedo: noon sun some 10 deg at 80 deg latitude. Snow now gets its own blue fill in `g3` by the sun's height (`_GrSun`, nothing at night). Under cloud it is off (2027-01-01, it glowed blue): `Sky()` in `MiniSystemGround.cs` asks EVE's `SampleCoverage` on a 192 km grid, 4 points a frame (0.2 ms), into `_GrSky`; whole grid at once only at the start or after a 60 km jump (some 40 ms). `Ground.set cover=0` (TUNE) for before/after: `logs/firstflight/snowGlow_*.jpg`.
- **Where** (`sheet` in `Ground.shader`): flat snow where the snow line is under 200 m. Wind ridges long east-west (7 x 1.8 m, 22 x 5 m, drifts 260 x 70 m; patterns 11-13), blue ice patches with plate cracks, crevasse fields (cracks 47 m apart, up to 7.6 m wide, some bridged). All drawn, nothing raised or collidable: a craft stands on a crevasse.
- **A bug behind much else:** the plugin held no reference to `lines.png`, so a scene change could free it and the shader read grey (snow line 2040 m, chalk .5). Held now (`lineMap`). Earlier pictures of snow and chalk may have been taken like that.
- **Snow at a low line:** where the line is under 150-300 m the map's white counts as snow (the line's wandering laid bare soil on the ice's edge); line at 0: snow on all that is not steep.
- **Seen:** `logs/ground/ice/{sheet,front}.jpg`, `img/groundBiomes/*{ice,Shelf}*`. Cost on the ice: none measurable; meadow `m2` 8.2 -> 8.9 ms and 103 against 115 fps for all of our ground, not split by cause.
- **Shelf front, cause of the dark strip and square steps** (fixed, live too): stock `PQSLandControl` (order 9999991, after our terrain) has `IceCaps` with `minimumRealHeight` 20 + `alterRealHeight` 10: a flat 30 m floor over the sea to some 45 m depth. Both 0 now (`MiniSystemKerbinLandClass.cfg`). Found by disabling mods in game and rebuilding the sphere; the offline tool on `ground.bin` never shows it.
- **Dull grey at the ice's edge** (fixed): the coarse snow line rises near a warmer sea. `lines.png` alpha now holds the map's ice share; ice there is snow and sheet whatever the line says.
- **Walls:** on ice, steeper than about 11-22 deg (the front is only a ~25 deg slope): level snow layers, bluer towards the water (`face`). Vertical cracks were tried and read as drawn-on map lines.
- **Open:** close up the snow has ridges but no grain; shelf heights 35-170 m accepted by the user (2026-12-31); the front is sheer (2027-01-01, the user: "sheer with big teeth for now"; live): the finest mesh (level 12) has points 38 m apart, so the narrow face comes out as slanted teeth on the north coast; level 13 gives finer flutes but is planet-wide, cost not measured (`logs/ground/ice/sheer_level1{2,3}.jpg`); the old slope's dll is `backups/2027-01-01_preSheer/`; no flat-topped bergs (Parallax's GiantBerg only); crevasses lie by chance, not by the front or the grounding line; patterns near 78 deg can differ between flights (the frame's 6 deg hysteresis). The stock classes' `alterApparentHeight` (IceCaps 100) is left as it was.

### The test scene (`tools/ground/`; frozen: the shader goes on in `tools/ground/game/`)
`pack.py` (pictures) and `grass.py` (Parallax's grass models), the patches by `../kerbin/game/canopy/lab/patch.py hill 2.5 -78.3` and `side 28.24 -48.95`, Parallax's grass pictures by `LAB_DO=Pics.Run PICS="BUNDLE|name.dds,.." lab.sh`.
`shots.sh "m2 r30" pics+bumps+brown+thick now+grass` (`TIME=1`: frame times), options at the head of `Lab.cs`, `sheet.py` lays pictures side by side. 5 to 15 s a run; pictures in `logs/ground/` (not in git).
In the scene Parallax's shader gets no light from the sky: its black shade there is not the game's.
