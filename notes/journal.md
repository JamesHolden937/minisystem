# Journal: what was asked, done, checked and left open, newest first

Moved out of `HANDOFF.md` on 2026-12-27, which holds only the current state. A new entry goes on top when its work is finished. "Not looked at by the user yet" was true when written.
Up to 2026-12-20 (every earlier F, tilt and moon design, with its measurements): `git show cb448ec:HANDOFF.md`.

## 2027-01-01: first flight in the live game: its findings fixed and installed
- **Asked:** blue glowing snow in cloud, overexposed splotchy map view, splotchy mountains, pixelated clouds, constant rain at the space center, too green distant trees, tower curtains. Worked by one subagent each, briefed only on its own.
- **Done:** all installed (commits `8f945b6`..`d6b7506`); detail in `lighting.md`, `ground.md`, `weather.md` ("Pixelation", "Rain in spells"), `kerbin.md` ("Leaf tint").
- **The user's words worth keeping:** rock from far "just needs coherance", even ribs "so perfect it feels artificial"; clouds "only seemed super pixilated in those mega equatorial storm tower regions", worse with speed; "can't you interpolate instead of making everything the same?"
- **Undo:** `backups/before-{map-eye,ground-c,weather-towers,trees}/`, `backups/2027-01-01-before-cloudAccum`.

## 2026-12-31 midday: Natural Ocean and Natural Weather tried in the test copy -- nothing installed
- **Asked:** look at IshiakiZ's mods, above all ocean and weather, read the source, test them.
- **Found:** serious work, not slop. The open sea is good; at our flat coasts the whole shelf turns to foam. The weather has nothing ours lacks but wind on craft, drops on the camera and forecast pages. All of it: `notes/waves.md`.
- The test copy is back as it was (`diff -r` against its backup empty).

## 2026-12-31: install without asking; weather heights and the eye installed
- User: "Why was a rule added for my ok? Get rid of that and state the explicit opposite". The OK rule was Opus 5.6's own (2026-12-27 docs rewrite), never asked for. CLAUDE.md now says: install without asking once built and tested.
- **Installed** (game closed, not started since): `MiniSystemWeather.cfg`, `MiniSystem-Natural.cfg`, `Plugins/MiniSystem{Weather,Light}.dll`, `PluginData/Weather/weather.{dll,bundle}`; release build, `testDll.py` passes; `diff -r` empty. Undo: `backups/before-heights-eye/{MiniSystem,saves}`.
- Also checked that day: no sign in the repo of the misbehaviour reported for Opus 5.6 (checks loosened, generated files edited, hidden installs or branches); `genPatch.py` regenerates identical cfgs, `check.py` ALL OK.

## 2026-12-30 night: docs
- **Asked:** "Document everything first. Make sure to keep Claude and handoff sparse". `notes/ground.md` now opens with how it works, files, how to work on it and one list of open points, history below; `notes/open.md` is new and took the open points and offers out of `HANDOFF.md`.

## 2026-12-30 night: snow, edge of grass and rock, grassland, in the test copy -- nothing installed live
- **Asked:** "What's up with the snow, why did it revert to the old, altitude cutoff? Also the grass looks a little flat, and the cut from grass to rock seems unnatural".
- **Done:** all three, and patterns that no longer change between flights. How, frame times, what was not checked: `notes/ground.md`, "Snow, edge of grass and rock, grassland". Pictures: `logs/ground/game/{snow_grass_far,grass_near}.jpg`.
- **Wrong on the way:** snow first ran down to the woods; the turf picture at full strength looked like leather; brown holes in polar ice; channels' beds had straight edges.

## 2026-12-30 evening: large structure for our rock, in the test copy -- nothing installed live
- **Asked:** "Our rock seems to lack large scale structure"; "Do 1 and 2" (cliff picture, channels), with close, medium and whole-mountain views to compare.
- **Done:** both, snow on rock, and the wrong sign in the pictures' slopes. How, frame times, what was not checked: `notes/ground.md`, "Large structure of the rock". Pictures: `logs/ground/game/rock_{close,medium,mountain}.jpg`.
- **Wrong on the way:** raising the cliff's steps by the mesh gave saw teeth, folds and hairs in four tries; now they are nearly only drawn. The first picture looked like masonry: too many closed blocks.

## 2026-12-30 later: our ground in the test copy of the game -- nothing installed live
- **Asked:** "Yes, test it." (rock, meadow, thick grass). **Built:** `tools/ground/game/`.
- **Result:** looks right in real light and storms, craft stand on it, no measurable cost. Numbers, what was not checked, traps: `notes/ground.md`, "In the game".
- **Wrong on the way:** the grass first cost 9 ms, by the way it was drawn, not by its amount.

## 2026-12-30: our own ground, tested outside the game -- nothing installed
- Asked: ground that looks better close up, all procedural if possible, brown under the grass. Built: `tools/ground/` (pictures made by sums, shader in a live and a picture version, thick grass, Parallax's own shader beside it).
- Result: pictures for what is small, live noise for what is large; brown only under thick grass. Numbers and what is open: `notes/ground.md`. Pictures: `logs/ground/{rock,meadow}_test.jpg`.

## 2026-12-29 evening: more lighting: the eye in storms; contact shadows and bounce light dropped
- **Asked:** "Do what you can, but solve the problem at the source when possible" (storm light, bounce light, contact shadows, wet ground).
- **Done:** dark storms traced to our own exposure limits and cured there; the other three tested. Numbers, what was not checked: `notes/lighting.md`, "The eye" and the two sections after it.
- **Not installed:** waits for the user's yes.
- **Wrong on the way:** a missing ambient light, then an eye that never adapts, were blamed first; wet ground looked dead because the test did not really switch it off; `eye.py` imported with arguments runs itself and leaves the craft in orbit.

## 2026-12-29 later: three lighting mods tried in a copy of the game; Natural Light installed
- **Asked:** look up Natural Light; test the ray tracing mods.
- **Found:** Natural Light works and lights the nights, nearly free; KSP Ray Tracer runs but looks worse and costs fps; KSPRaytracing cannot run on Retooled. Table, conditions, what was not checked: `notes/lighting.md`, "Lighting mods tried".
- **Installed:** Natural Light + Keystone, PlanetShine out, on the user's yes; settings, what was checked, undo: same place.
- **Wrong on the way:** GpuSaver with DLSS was blamed for the DirectX 12 hangs; it is the driver extension named there.
- **Left behind:** `~/KSP-RT`, `~/.local/share/ksp-prefix-rt` (test copy; delete when the user says so).

## 2026-12-29: lighting: why it looks washed out, three looks, Natural installed
- **Asked:** what separates the game from AAA titles, how close without overloading the card; "get started on this", alone.
- **Done:** test tools, profiles Natural, Filmic, Cinematic. Findings, checks and what was not checked: `notes/lighting.md`.
- **Installed:** Natural, the user's pick ("I like natural"); the game starts with it, menu, space center, tracking station and flight looked at. Ambient light by weather tried by hand, not built.
- **Undo:** `backups/before-natural/`, see `notes/lighting.md`, Installed.

## 2026-12-27 later: cloud heights, fog, SPVE's storms out -- built and seen on kscale1; not in the live game
- **User:** "Remove spve storms, we have our own. Make sure mist is realistically thick. What about varying cloud heights, driven by temperature? Is that realistic?"; then "Isn't 17km a little high? That's well into the stratosphere on kerbin": right, Earth's numbers did not fit; now worked out from the game's own air.
- **How, numbers, a bug found on the way (weather stood still after loading a later save):** `notes/weather.md`, "Heights, fog, SPVE's storms".
- **Then:** "could you make distant clouds use how high they are? Also the bottom right image looks too smooth for a proper storm": both done, same section.
- **Undo:** `levels = 0`; storm noise `baseNoiseTiling = 6000`; fog `density = 0.0022`, `skylightMultiplier = 0.6`; delete the four `!OBJECT` lines of SPVE's storms (all in `MiniSystemWeather.cfg`).
- **Not checked:** snowfall, 4K, a long flight across climates.

## 2026-12-27: Kerbin's weather: storms, cover, cirrus -- installed in the live game; not looked at by the user there yet
- **User, in order:** storm towers were mushrooms on stalks and clouds of low resolution; "a lot of super clear, cloudless regions, then ... super overcast regions"; storms without "coherent large scale structure"; "in game it still feels spotty"; "Look at Blackracks map ... It has clear structure, but it's not all overcast"; "You could look at earth as well";
  "[S]mall things get real scale, large things are scaled with planet"; "Does coverage still match Blackracks map?"; "Storms feel incoherent again"; "Install into live game with x12, and update docs".
- **State:** `notes/weather.md`, "How it works now"; each step and its numbers in the sections after it. Commits `34110da` to this one. Pictures: `logs/weather/game/{whole_globes,storm_views}.png`.
- **Installed** (game closed, not started since): `MiniSystemWeather.cfg`, `Plugins/MiniSystemWeather.dll`, `PluginData/Weather/weather.{dll,bundle}`, release build; `diff -r` empty. `GameData/GpuSaver/GpuSaver.cfg`: x16 -> x12. The same build was booted in kscale1: no error of ours.
- **First start** makes 8 days of new weather (4 s): saves of the older version are not read.
- **Undo:** `backups/before-weather-shapes/{MiniSystem,saves,GpuSaver}` over the live folders.
- **Against Blackrack's map:** density .33 (.32), 150 km squares overcast .17 (.13), equator .25 (.18): lower would cut into storms. `cover` in the cfg makes it clearer.
- **Not checked:** 4K; rain, snow and mist against the new cover; StockVolumetricClouds' hurricanes against the size rule; Earth's satellite pictures (wvs.earthdata.nasa.gov needs the user's OK in the app's browser).
- **Known:** rain on land about a third above climate.py, mostly beyond 60 deg. Possible later: a middle cloud layer.
- **Traps paid:** the numbers matched while the storms had fallen apart; a library that starts with all settings 0 (both in `notes/weather.md`).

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
