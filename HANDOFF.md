# HANDOFF — read this first, rewrite it last

Design, commands and traps: `CLAUDE.md`. Visual layers: `notes/visuals.md`. Our own planets: `notes/procPlanets.md`. The long history up to 2026-12-20 (every
earlier F, tilt and moon design, with its measurements): `git show cb448ec:HANDOFF.md`.

**Next step: the user's look at Kerbin in the live game (live weather, its frame rate at full resolution; no shimmer where trees end, the space center's new place, title screen, dark night side, sea ice, woods and ice from orbit; before that: tall cliffs, woods in rain).** Also offered, no answer: climate features within biomes; smaller craters (5-40 m) on the Mun; a flight with and without our Parallax additions to measure their cost; smoother canopy for woods beyond 2 to 3 km.

## 2026-12-27 late: storms whole again -- works in kscale1, NOT in the live game
- User: "Storms feel incoherent again". The latitude correction of the section below had broken up the storms at the equator; it now leaves them out, and fair-weather cloud is fainter from orbit. `notes/weather.md`, "Storms whole again". Pictures: `logs/weather/game/{whole_globes,storm_views}.png`.
- Slightly more overcast than Blackrack's map (150 km squares .17, his .13); `cover` in the cfg lowers it.
- **Next: the user's OK** to install, as listed in the section below (same files; the release build in the repo folder is this one, booted once).

## 2026-12-27 evening: cloud by latitude as on Blackrack's map; a crash fixed -- works in kscale1, NOT in the live game
- User: "Does coverage still match Blackracks map?", then "Yes." to moving cloud from the equator towards 45 to 75 deg. Done: .22 .19 .30 .48 .58 by 15 deg (his .18 .19 .32 .49 .65). `notes/weather.md`, "Against Blackrack's own map". Picture: `logs/weather/game/lat_globes.png`.
- On the way the test game crashed: `weather.dll` started with all settings 0. Fixed, with two guards; `build.sh` now tests the library itself. `notes/weather.md`, "Traps". The live game's older version has neither the array nor the ranking.
- **Next: the user's OK** to install everything since `0660a7a`: `MiniSystemWeather.cfg`, `Plugins/MiniSystemWeather.dll`, `PluginData/Weather/weather.{bundle,dll}` (release build, in the repo folder, booted once), and GpuSaver x16 -> x12. The approvals asked for in the sections below are the same one.

## 2026-12-27, after that: weather follows the land's size rule -- works in kscale1, NOT in the live game
- User: "We should follow the same rule as land. [S]mall things get real scale, large things are scaled with planet". Only the tropical storms broke it (2.5 x too large); fixed. Table: `notes/weather.md`, "Sizes". Picture: `logs/weather/game/sized_globes.png`.
- Installs with the section below; same files, release build in the repo folder.

## 2026-12-27 last: clear structure without overcast -- works in kscale1, NOT in the live game
- User: "Look at Blackracks map. Or your own. It has clear structure, but it's not all overcast.", then "You could look at earth as well". Done from the painted maps: cloudiness is now a rank, drawn with their tones. `notes/weather.md`, "Clear structure, not all overcast". Pictures: `logs/weather/game/open_{globes,views,high}.png`, `globe_open.mp4`.
- **Earth not looked at:** opening wvs.earthdata.nasa.gov in the app's browser needs the user's OK at the computer.
- **Next: the user's OK** to install everything since `0660a7a` (list three sections down) with GpuSaver x16 -> x12 (or x9). The release build is in the repo folder, booted once: no error of ours.
- **Not checked:** 4K; rain, snow and mist against the new cover.

## 2026-12-27 later: storms no longer spotty, cirrus simulated -- works in kscale1, NOT in the live game
- User: "in game it still feels spotty. Also are you simulating cirrus clouds, and other layers separately?" EVE's cirrus layer had the painted map over our storms; storms were cut into specks. Both fixed: `notes/weather.md`, "Still spotty; cirrus". Pictures: `logs/weather/game/{storms_from_space,tyz}.png`, `ts_warp_new.mp4`.
- **Next: the user's OK** to install (list two sections down) with GpuSaver x16 -> x12 (or x9). Possible later: a middle cloud layer.

## 2026-12-27: large-scale shape of storms -- works in kscale1, NOT in the live game
- User: "the storms that are generated don't seem to have a lot of coherent large scale structure, fix that". Done: fronts, spiral arms, dry slots, high-cloud shields, contrast in the drawing. Why, numbers, knobs: `notes/weather.md`, "Large-scale shape of storms". Pictures: `logs/weather/game/{storms_from_space,tyz}.png`, `ts_warp_new.mp4`.
- Installs together with the section below (same files). First start after it makes new weather (4 s).
- Known: rain on land about a third above climate.py, mostly beyond 60 deg; on the farm at 1152 x 648 in flight 5.71 ms a frame against 5.44 painted.

## 2026-12-26 night: storm towers, sharpness, cloud cover -- works in kscale1, NOT in the live game
- User, on the live game: storm towers were mushrooms on stalks, "clouds seem to be rendering at a lower resolution than usual, fix that too", and "There's a lot of super clear, cloudless regions, then there are these super overcast regions".
- Done: towers with a real shape, cover that leaves EVE's noise something to carve, fair-weather cloud and cloud groups. Why and numbers: `notes/weather.md`, "Shape of towers, sharpness, cover". Pictures: `logs/weather/game/{tyz,globe_final}.png`, `storm_fly.mp4`, `ts_warp_new.mp4`.
- **Next: the user's OK** to copy `MiniSystemWeather.cfg`, `Plugins/MiniSystemWeather.dll`, `PluginData/Weather/weather.{bundle,dll}` (release build, in the repo folder) with the game closed, and to set x12 instead of x16 in `GameData/GpuSaver/GpuSaver.cfg` of the live game: that is another mod of the user's.
- **Not checked:** 4K; rain, snow and mist against the new cover (their code is unchanged). (Merging storms and missing fronts: solved in the section above.)

## 2026-12-26 late: clouds seen from the tracking station -- installed in the live game; not looked at by the user yet
- User: "dlss really smears and jitters the clouds. I tested in tracking station, not in flight. also, the cloud layers look relatively back, it kind of feels like we're back in volumetric clouds v4. what could we do about that?"
- Three faults, all fixed: Retooled gives DLSS a false drift in map view; our far maps had no mipmaps; they had no light and shadow. How, numbers: `notes/weather.md`, "Map view, tracking station, orbit". Pictures, clips: `logs/weather/game/{dlss_before_after,final}.png`, `ts_*.mp4`.
- **Installed** with the user's OK (the live game itself was not started). Undo: copy `backups/before-weather-far/{Plugins,PluginData}` over the live folder; saves from before: `backups/before-weather-far/saves`.
- **Not checked:** 4K (the farm has no room for it); FSR and XeSS, which get the same motion; the smear on other planets.

## 2026-12-26 night: live weather on Kerbin -- installed in the live game; not looked at by the user yet
- User: "is this ready to be implemented in game? for effects that don't exist yet, just skip them. do completely generated cloud map if it isn't overly expensive and bad looking"; "record clips ... so you know clouds move coherantly, both localy and globaly".
- Built: simulation on its own thread, cloud maps generated on the graphics card, on EVE's layers; clouds held by mountains, valley and sea mist, rain, thunder, falling snow, wet ground; saved with the game. How, numbers, traps: **`notes/weather.md`**, "In the game".
- **Cost:** nothing measurable near the ground, .6 ms a frame at 150 km. Clips and pictures: `logs/weather/game/`.
- **Installed** with the user's OK (release build; the live game itself was not started). Undo: `enabled = false` in the live `MiniSystemWeather.cfg` for the painted clouds, or put `backups/before-weather/MiniSystem` back; saves from before: `backups/before-weather/saves`.
- The painted cloud maps show only until the weather is ready and in the main menu.
- **Skipped:** dust, lying snow, cloud base. **Not tested:** end of the note.
- The simulation's own open points: rain off near the poles, too low over the seas.

## 2026-12-26 evening: shimmer between trees and canopy, space center by the sea -- installed in the live game; not looked at by the user yet
- User: "I'm seeing some flickering where trees are switching canopy to parallax billboard. also we should probably move the space center closer to the coast."
- **Shimmer:** a dither fixed to the screen; now fixed to the ground. **Space center:** 4 km east; 3.5 km from the nearest water (was 5.9). How, numbers, proof: `notes/kerbin.md`, the two sections before "Traps". Pictures: `logs/kerbinGame/{flicker/high/compare,site/sheet,site/stand}.png`.
- **The live save has a plane on the old runway** ("Untitled Space Craft", PRELAUNCH): it now stands in the meadow 4 km west. The user was told to recover it; the save was not touched.
- Undo: copy `backups/kerbin-before-coast/` over the live folder. Saves: `backups/saves-before-coast/`.
- **Not checked:** 4K; the shimmer by the user's own eyes; a take-off or landing; MechJeb's autoland; loading that old plane.
- **Offered:** the same cure for the sea ice's dither.

## 2026-12-26 last: Kerbin on the title screen -- installed in the live game; not looked at by the user yet
- User, with a picture: "kerbin looks broken on title screen". Same new orbit map: the title screen draws its own copy with another pass of the shader, where our sea highlight covered all water. The plugin now sets that copy's highlight too. `notes/kerbin.md`, "From space".
- **Checked** on kscale1: title screen after a start and after coming back from a game; tracking station day and night; no exception of ours. Pictures: `logs/kerbinGame/menu/`. Undo: copy `backups/kerbin-before-title/` over the live folder.
- **Not checked:** the title screen's other scene (the Mun one), which has no Kerbin of this kind as far as Parallax's code shows.

## 2026-12-26 later: Kerbin's night side glowed grey -- installed in the live game; not looked at by the user yet
- User, with a picture: "right now the night side of kerbin looks like this in tracking station". Came with the orbit map of the section below: Parallax's shader for it adds an ore-scan picture it never declares, grey when there is no scan. Our plugin now supplies a clear one.
- The grey also lay over the day side, so the orbit map's colours were matched anew. Cause and numbers: `notes/kerbin.md`, "From space". Pictures: `logs/kerbinGame/final3/`. Undo: copy `backups/kerbin-before-night/` over the live folder.
- **Checked** on kscale1: tracking station and 900 km, day and night; ground after orbit; a made-up ore scan shows and goes away; colours at 158 / 176 km; `testDll.py`; no exception of ours.
- **Not checked:** map view in flight (same material); a real ore scan.

## 2026-12-26: sea ice of our own, woods and ice from orbit -- installed in the live game; not looked at by the user yet
- User: "can you use the canopy system for ice? also is our current ice placement even realistic? implement both, if possible. also is the canopy system currently visible from space? you could use a parallax texture for trees from space, and blend with canopy once it makes sense"
- **Placement was not realistic** (ice from 60 deg, where our climate has 10 C). Now by temperature and currents: from 65 to 70 deg on, further towards the equator on the western side of oceans. **Ice is drawn like the canopy**, floes, leads and ridges; Parallax keeps only the icebergs.
- **From space:** the canopy ended at 50 km. Terrain, woods and ice now last to 160 km, then a repainted orbit map in the same colours. No Parallax texture for woods from space: that was the fault there (its grass, kilometres wide).
- How, numbers, places to look, traps: `notes/kerbin.md`, "Sea ice of our own", "From space", "Traps". Undo: copy `backups/kerbin-before-space/` over the live folder.
- **Checked** on kscale1: near, far and from orbit; frame times; no holes at 700 m/s; ground after a trip to orbit; a landed craft through 4 reloads; no exception; `testDll.py`.
- **Not checked:** 4K; the climb through 160 to 172 km as one motion; a craft or Kerbal in the ice (it has no colliders); the orbit map's ice under a high Sun.

## 2026-12-25 last: cliffs, trees against canopy, white trees, sea ice -- installed in the live game; not looked at by the user yet
- User: "the cliffs look unnaturally sharp ... if this is actually realistic, feel free to keep it like this"; "places where trees from the canopy and parallax still disagree"; "up north, around 60 degrees Lat, sometimes the canopy draws trees white"; "is the sea ice a parallax scatter? could we make it visible from further?"
- **Cliffs:** to 160 m high unchanged (realistic); taller ones lean back and are more gullied (84 deg became 67).
- **Trees and canopy:** the canopy of tiles 3 to 12 km off now uses the very mask of the trees that will stand there.
- **White trees** were Parallax's far trees wearing rain puddles, not the canopy, at any latitude. Cured in both.
- **Sea ice**: replaced on 2026-12-26, above.
- Causes, numbers, proof: `notes/kerbin.md`, "Tall cliffs lean back" and the three sections from "Canopy and trees, coarser tiles". Pictures: `logs/kerbinGame/differ/{cliff,wetfix,ice2}/sheet.png`. Tools: `kerbinDiffer.py`, `kerbinWet.py`.
- Undo: copy `backups/kerbin-before-ice/` over the live folder.
- **Not checked:** 4K; ice from above the clouds; the southern ice; real rain (the soaked state was forced); the orbit map keeps the old cliffs (not visible from there).

## 2026-12-25 night: four earlier fixes -- installed in the live game; not looked at by the user yet
Causes, numbers, proof are in `notes/kerbin.md` under the names in brackets. Undo: copy the named folder in `backups/` over the live one (newest first).
- **Woods vanished on approach** ("Woods that vanished on approach"; `kerbin-before-trees`): Parallax's own noise left out five of six trees. Near woods are now six times as full as before; if too dense: `DENSITY` in `config.py`, then `lab.sh bake` and `canopy/build.sh`.
- **Grey ground between crowns, canopy on rock** ("Grey ground between crowns, canopy on rock"; `kerbin-before-rocks`): one slope rule for both. Steep slopes are barer than before, near and from orbit (woods 26 % of the land there, were 30).
- **Ground computed three times faster**, same ground ("Faster ground"; `kerbin-before-faster`), and the canopy stays on tiles without trees ("Canopy stays where no trees stand"; `kerbin-before-keep`).
- **Full terrain detail and real trees at speed** ("Full detail at speed"; `kerbin-before-speed`): BurstPQS's fixed 500 m/s limit follows the measured cost on Kerbin.
- **Not checked:** 4K, with the added trees too; a big craft; physics warp; long flights; tree colliders in a landing; palms and baobabs on slopes (Parallax's rule, no canopy); low sun.
- User also asked to look at **Mirage** (ballisticfox's streamed virtual-texture terrain for Sol): closed beta, no public source or download found. Its tiles hold ready-made height, colour and normals; our ground is computed. Nothing to use yet.

## 2026-12-25 late: the user's first flight over Kerbin, four fixes -- installed in the live game; not looked at yet
- User: "kerbin's grass is an odd green, reference stock for a more balanced color. also the meadows west of KSC have a bunch of yellow and grey spots on them. also do the forests need to be so dense? also DLSS really blurs the canopies and billboard trees".
- All four done; causes, numbers, proof: `notes/kerbin.md`, "Greens, woods, flight blur". Pictures: `logs/kerbinGame/west3/sheet.png` (20 to 180 km west), `dlss6/full.png` (blur, before left, after right).
- **How the user looks:** from a plane a couple of hundred metres up, west of the space center. `kerbinWest.py` takes a picture every 10 km there.
- Undo: copy `backups/kerbin-before-greens/` over the live folder; for the blur fix alone, delete `Plugins/MiniSystemPlanetMotion.dll`.
- Seen on kscale1 at 1600x900 only (4K does not fit in GPU memory there). Heights did not change.
- **Not checked:** other bodies' scatters with the motion fix; several craft close together, EVA and IVA in flight; the frame cost at 4K; the woods away from the west; the canopy against single trees in the lab since the trees were thinned.

## 2026-12-25 night: our own Kerbin is in the game, with distant woods -- installed in the live game
How everything works, commands, traps: **`notes/kerbin.md`**, "In the game". Here: what the user asked, what was seen, what is open.

**What the user wants**
- Two lines for Kerbin: "kerbin is kind of like a nursery in the game", and "earth, but more green, perfect, and no big cities". Not flat, not tamed: "an absolutely stunning gorgeous home ... make it recognizably stock kerbin".
- "we probably shouldn't be hand placing anything, except for the stock height map and biome map as reference. Everything else should be logically generated." "make sure all rules use our land." Everything runs by rule now.
- "we've got to preserve shape though. it's got to be kerbin."
- Looks at pictures and says what feels wrong. Twice that found a missing cause in the rules, not a matter of taste: cliffs at the space center ("wouldn't strip islands feel better?": river sand was missing), rivers "very straight and geometric" (they
  followed the pixel grid). So look for the missing cause before placing anything by hand.
- Laythe waits: "Let's work on kerbin first". Kerbin must not be toned down for Laythe; Laythe gets really alien instead (`notes/worlds.md`).

- "get our kerbin working in game so I can test it"; the canopy: "because it doesn't look too great right now, doesn't match up with the trees well. fix it offline first" -> rebuilt from Parallax's own trees in an offline lab, then shown in the game.
- "forget about other sites, we'll deal with em later": only the space center has level ground. No new tree models or packs.

**What is in the game now**
- Ground, colours, biomes and orbit map from `data/kerbin/{height16k.r16,biomes.npz}` (final, frozen; `tools/kerbin/make.sh` makes them again in 7 min; the 16k map is not in git). Oak, pine, palm and baobab stand where the climate wants them.
- Woods beyond the last single trees: layers cut to the shape of Parallax's crowns, same places, same colours, complete at 2.75 km.
- **White beaches** had two causes: stock's land classes added their colour to ours (`MiniSystemKerbinLandClass.cfg`), and sand clips under a bright cloud (`Shown()` in `KerbinGround.cs` holds sand back). The user has always had white beaches on
  TPR's Kerbin too: there it is Deferred's `ambientBrightness` 0.9 (`~/KSP-Retooled/GameData/zzz_Deferred/Deferred.cfg`; 0.6 cures it, dims shade everywhere). Told to the user, not changed. Pictures: `logs/kerbinGame/white/`.
- **Snow** looked like bare rock (dark rubble texture above 2.5 km): `Shown()` paints it up to 1.6, brighter than white, there.
- **Square tiles along every shore**: Parallax's `_PlanetRadius` stayed 0; our plugin sets it, for every planet.
- Pictures: `logs/kerbinGame/{u2b,u5,u6,u8,u9}.png` (game), `lab8.png` (offline, single trees left, canopy right).

**Checked:** in kscale1, same mods as the live game: heights as offline within 1 m on most spots (2.4 m on a needle ridge, 7 m on the ice cap); 16.6 ms a frame at the 60 fps cap, standing and flying, GPU 33-46 % (measured before the last colour change);
no exception from our plugins; `testDll.py` passes; `diff -r` with the live copy empty; saves before it in `backups/saves-before-kerbin`. No craft stood on Kerbin.
**Not checked:** the ice caps in sunlight (fog and dusk in both pictures; low snow is .85); a real landing or launch; long flights; IVA and map view; other planets with the corrected radius (their mixed ground textures now follow height, as Parallax means them to); `check.py` and `verify.py` were not run again (no orbit or size changed).

**Open, in order**
1. User's verdict on the four fixes above.
2. Other launch sites (postponed by the user); Mahi Mahi stands at 540 m under the sea.
3. Badlands look like yellow sand with pits, not striped red canyons. Wetlands, oases, shores by warmth.
4. Mountains: one kind only; `planet.npz` already holds origin and ridge direction of each range ("let's worry about that later").
5. Shallows under a closed cloud cover are pale beige. From 9 km up, coarse triangles of sand along the strip islands. Small groups of needle trees in oak woods fade out far away.
6. Rivers end bluntly where their water begins; hills of 170 to 260 m 5 to 15 km from the space center; a few rivers end in small lakes.

**Traps paid**
- Colours were tuned by eye for a day against ground that something else was brightening. When a colour looks wrong, read the mesh's vertex colour first.
- **Look at the finished result, not at a stage before it**; a rule must read the same land that is built; tune simulations on Earth, never on Kerbin.
- Water is what lies below sea level in stock's height map; its biome map paints the shallows as Shores.
- `moveBiomes.py freeze` refuses while the final map exists. Don't delete that map: every later step is built on it. `logs/procKerbin/whole/` (7 GB) and `logs/stockMaps/Kerbin/` are needed to build and view.
- The canopy's pictures need `lab/lab.sh bake` once per machine; `PluginData/` is not in git.

## 2026-12-24: the Mun's mesh at level 12 -- installed in the live game, rocks not seen yet
- User, after the measurement below: "just install it." `LEVEL` in `tools/munpqs/export.py` writes it into `MiniSystemMun.cfg`: `Preset` nodes for Kopernicus and `spawnChance / 64` for the rocks.
- **Checked on mini0** (no Parallax there): Kopernicus edits all three presets; the game runs level 12; the user's ship landed at 30, 80 on a copy of the live save was set on the new ground by the game
  itself (it compares the save's `PQSMax`), 18 of 18 parts, about 1 m higher, turned 6 deg, still.
- **Not checked:** the rock patch from the config (kscale1 did not fit: 0.2 GB of GPU memory short). The same factor was measured at run time through `MeshLevel.cs`. Look at a landing spot on kscale1 when it fits:
  boulders everywhere = the patch did not apply.
- Undo: `LEVEL = 9`, `export.py --cfg`, copy the cfg. Save from before: `backups/default-before-munLevel12/`.

## 2026-12-24: the ground is flat from close up -- cause found, cost measured
- User: "the current mun is good, but from the ground it can be flat and boring". The skyline is not the reason: from ground under 5 deg its highest point is 5.3 deg up (median), the real Moon's 4.3.
- **The game drew the Mun at mesh level 9 (points ~100 m apart), not 12**: `settings.cfg`'s terrain preset overrides the config, so the craters under some 300 m were not there.
- Level 12 costs 0.3 to 0.8 ms a frame at 3200x1800 (6-7 ms in all; 60 Hz allows 16.7), level 13 up to 1.1. Only if the rocks are thinned to match; otherwise they multiply by 4 per level.
- Numbers, traps, what is not checked: `notes/mun.md`, "Mesh level". Tool: `tools/farm/meshLevel.py`. kscale1 is back to 1600x900 without the test plugin.
- Other ideas given to the user: rocks round fresh craters and at the foot of slopes, landmarks worth landing at.

## 2026-12-24: flowchart of how the Mun is generated
- User asked for it: every step's inputs, settings and measured outputs. `logs/procMun/munPipeline.html` (not in git), also published as a private artifact, "How the Mun is made".
- A snapshot of the fourth version: it does not follow later changes to `procMun.py` or `craterLayer.h`.

## 2026-12-24: our own Mun, fourth version -- installed in the live game, tested on kscale1
- User: "I think we should probably have a rule that relief should be a bit higher than realistic ... if agree, re-generate the mun based on that principle." Agreed; rule and reasons are in
  `procPlanets.md`, numbers in `notes/mun.md` ("Sizes and battering"). Same places as the third version; mountains and basin walls taller, highest point 16.0 km (was 14.1), slopes unchanged.
- Pictures: `logs/munTour/{g4,n7}/` (`sheet.png`: third version left, fourth right).
- Undo to the third version: `backups/mun-before-relief/`. Saves: `backups/saves-before-relief/`. No craft was at the Mun.
- `munTour.py low` can crash with "not enough values to unpack": the game had not written its log yet; run it again. Don't run two `demo.py` commands at once: both compile the same file.

## 2026-12-24: our own Mun, third version -- replaced by the fourth
- User picked strength 2 of three: "get #2 into my game". Smaller features, separate seas, ray craters, dark-floored craters, more battered; highest point 14.1 km (was 20.4).
- How, sizes against the real Moon, places: `notes/mun.md` ("Sizes and battering", "The map"). Pictures: `logs/procMun/battered/`, `logs/munTour/{g3,n6}/`.
- Also changed: rocks up to 20 km height (`MiniSystemMun.cfg`), twice to four times as many wide craters in the fine ground on lava, sea and biome names moved to the new places.
- Undo to the second version: `backups/mun-before-battered/` (cfg, plugin, `Mun` folder). Saves: `backups/saves-before-battered/`. No craft was at the Mun.
- **Not checked:** the same list as below. Rocks and frame rate were seen at one landing spot only (sea, -17, -25).

## 2026-12-24 11:50: our own Mun, second version -- replaced by the third
- User, after the first version: "The rugged highlands are too perlin noise like. also I swear vram usage went up, but maybe it's just me. also there's some flickering on the night side sometimes."
- **Highlands** rebuilt without noise: worn craters on craters, ejecta swells, mountain rings as cliffs. Some great craters and canyons moved (6, 60 lost its canyon).
- **Night flicker** fixed: sunlight went through the Mun on far slopes; a small shader now shadows them. Flickering pixels down to the stars' own.
- **GPU memory:** our Mun uses 0.1 to 0.45 GB less than TPR's at the same spots. The game was updated the same day; that was not measured.
- Also fixed: a straight cliff up to 400 m high along longitudes -63 and 146.
- How, numbers, places: `notes/mun.md` ("The map", "In the game"). Pictures: `logs/munTour/{g2,n2,n5}/`.
- Undo to the first version: `backups/mun-before-highlands/` (cfg, plugin, `Mun` folder). Undo to TPR's: delete `MiniSystemMun.cfg` from the live game. Saves: `backups/saves-before-highlands/`. The live
  save had one craft in orbit at the Mun (35 km), none landed: terrain changes would bury or drop a landed one.
- **Not checked:** arches, monoliths and memorial; the change from orbit view to ground while descending; a real landing; the night shadow in IVA and on the map screen.
- **Found, not fixed: the other bodies' relief shows twice from orbit** (`notes/visuals.md`, "Relief shows twice"). Proposed to the user, no answer yet.
- krpcLab's pinned copy still has TPR's Mun.
- Traps: a new mod folder in a farm instance makes the farm treat it as unmeasured and refuse to start (GPU margin): put helper DLLs in the instance's `GameData/FarmAgent/` (`FrameLog.cs` for `munTour.py
  low`) and delete them after. `kspfarm restart` has no `--no-wait`: `stop`, then `start --no-wait`, poll `kspfarm do kscale1 status` (menu after 25 to 70 s). Unity needs its own `compatlibs` on
  `LD_LIBRARY_PATH` (`night/build.sh` does it).

## 2026-12-23: the Mun's gloss removed -- installed in the live game, not seen in game
- User: "should the dark areas be more glossy? vice versa? neither? do what is realistic". Answer: neither; moon dust is matt everywhere. Applied to today's Mun,
  from orbit and on the ground. Facts, and what Deferred changes: `notes/visuals.md`, "Gloss".
- Undo: empty `MATT` in `tools/bake/convert.py`, and remove the Mun's `@ShaderProperties` block from `MiniSystemParallax.cfg` (repo and live).
- Not tested: the look. Offered, no answer yet: Moho, Gilly, Ike, Dres, Tylo and Bop matt too (not Minmus and Vall: ice can shine).

## 2026-12-23: what each world should be -- under discussion, nothing built
- Ideas, decisions and the link to the user's design doc: `notes/worlds.md`. Tylo's squashed shape has its numbers and passed a plain test in KSP; it is not
  in the mod.
- Waiting for the user: whether Vall takes Eeloo's cracks, and a giant volcano on Duna above the height limit.

## 2026-12-22: clouds -- all installed in the live game, user has not looked at any of it yet
Method and numbers for each: `notes/visuals.md`.
- **Duna's dust storms:** the tiny spots replaced by Mars-like storms, as the user asked. Seen on kscale1 from 600, 150 and 40 km. Undo: `backups/duna-dust-pre-mars/`.
- **Tall clouds on Kerbin:** storm towers now as wide and as rare as stock's (`logs/shots/stormTowers.png`). Undo: `backups/clouds-pre-towers-20261222/`.
- **Horizon clouds** white at noon on Kerbin and Laythe (`MiniSystemCloudHaze`). Undo: delete the cfg from the live game. Warmer or whiter: `strength` in the
  cfg (0.45 leaves a slight cream, 0.6 is neutral).
- **All cloud maps** (12-20): Kerbin, Laythe, Duna, Eve, Jool compared with stock at the same scale (`logs/shots/{cloud,laythe}Compare.png`).
- **SPVE aurora:** untouched by MiniSystem, 2.5x wider in km than at stock size. Left alone unless it looks wrong in game.
- **Not looked at in game:** any of it from the ground beyond the above, map view, high latitudes, water reflections of far clouds, a whole flight, Duna's storm close
  up, re-entry effect thresholds, Scatterer on the other four bodies and at dusk.
- **Known leftovers:** gaps inside Kerbin's cumulus fields are clearer than stock's thin grey cover; Eve from above may be slightly whiter than stock. At the
  equator, lon 61, a straight-edged dark patch on Kerbin's ground, not on every boot, with old and new maps: not looked into.

## 2026-12-19/22: x2.5 system, terrain, orbit maps, delta-v page -- installed (not confirmed by the user in game)
- `verify.py` on mini0: 0 mismatches; `check.py` ALL OK. Live install and repo are identical (checked 2026-12-25).
- Delta-v page recomputed for x2.5 and pushed. Routed from Kerbin (direct + assists, m/s; unpatched in brackets): Mun 1720 (1134), Dres 5345 (2654), Eeloo 6034
  (2310), Duna 9846 (1656), Moho 10560 (3076), Jool 10909 (4793), Eve 11152 (2550). No pair is cheaper than unpatched.
- Save and settings from before: `backups/pre-2p5-20261219/`. Vessels in flight from older saves have wrong orbits.
- Only Duna's and Minmus's Parallax maps were looked at in game.

## Traps paid (farm)
- **kscale1 needs 13.3 GB of GPU memory + 1 GB reserve**, about what is free with the desktop running. Close other GPU programs, or pass a copy of
  `~/.config/kspfarm/config.json` with `reserve_vram_gb` 0 as `KSPFARM_CONFIG`.
- `kspfarm start` blocks until a save is loaded: load one with `kspfarm do` once the menu is up, or the start fails after 1 h. kRPC answers only then.
- Stock-scale run on kscale1: replace the MiniSystem link by a folder holding a dummy non-cfg file, or `kspfarm` finds no measured profile and refuses.
- kscale1's recipe links MiniSystem and adds `test/saves` (dry-run only, no rebuild yet). Its extra saves (`c_orb*`, `g*`, `lc*`, and `c0_*`, `g0*`, `lc0_*` at
  stock size) and raw Parallax bakes exist only in the instance.
- farmSync fails to rebuild trainer0/viz0 (another project's recipe: `GameData/ContractPacks/GAP` missing).

## Open, in order
0. Kerbin: its own list, above.
1. User's verdict on the new Mun in game.
2. User's look at the clouds in game.
3. **CommNet: the live `saves/default` still has `DSNModifier = 1` (checked 2026-12-25; the user was given the command); the design wants 0.02**, so ground stations reach 50x too far there. Game
   closed: `python3 tools/setDsn.py ~/KSP-Retooled/saves/default`. Never measured in flight.
4. krpcLab's farm runs the current x2.5 patch, but its notes still describe x0.2: `~/krpcLab/{README,CLAUDE}.md`,
   `~/krpcLab/{testInstances/README,kspSim/CLAUDE}.md`, `~/kspfarm/README.md`, `~/.claude/docs/ksp.md`. Its pinned copy lacks the plugin (no effect: no
   Scatterer there).
5. Laythe's and Duna's 3 km slopes are still below stock.
