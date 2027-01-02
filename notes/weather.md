# Weather for Kerbin (2026-12-26)

The simulation and the plugin that shows it on EVE's clouds. Installed in the live game (2026-12-27; "Heights, fog, SPVE's storms" 2026-12-31). **"How it works now" is the current state;** the sections under "In the game" tell why, in the order it was built, and later ones overrule earlier ones. User: "how far could we get from a full weather system without making it really expensive?", then "build an offline proof of concept ... build up to level 3, see how performance looks", then "do completely generated cloud map if it isn't overly expensive and bad looking".

Another mod's weather (Natural Weather) tried and read 2026-12-31, with what to learn from it (interface to other mods, wind on craft, gusts, lying snow): `notes/waves.md`.

## How it works now
| File (`tools/weather/`) | Does |
|---|---|
| `prep.py` | input of the simulation from our climate, heights and currents: `logs/weather/in_512.bin` |
| `weather.h` | the simulation, no dependencies; `struct Knobs` at its top holds every setting with its meaning |
| `weather.cpp`, `build.sh`, `draw.py`, `mist.py`, `closeup.py` | offline runs, checks, pictures |
| `fitLat.py` | fits `want`, cloudiness by latitude |
| `game/weatherDll.cpp` | the simulation as `weather.dll`, without a C runtime (see Traps) |
| `game/Weather.cs` | the plugin: thread, saves, patches and towers carried by the wind (`Tracks`), EVE's layers, map view |
| `game/Weather.shader` | the drawing: 14 passes, each named |
| `game/maps.py` | `PluginData/Weather/{tiles,ground,sim}.bin` |
| `game/build.sh`, `game/testDll.py` | build; the library tried under Wine (part of every build) |

1. **Simulation**, 512 x 256, a step of 900 s in some 11 ms on its own thread. State: winds of two layers, water, high cloud, mist, warmth the low air carries, recent rain (12 fields, saved with the game).
2. **Weather that makes shapes:** lows and highs form by themselves; fronts (`fronts()`); 40 tropical storms with spiral arms (`waves()`); dry slots by contrast with the air 200 km round (`surround()`).
3. **Cloudiness as a rank** (`rank()`): 0 the clearest place of the planet, 1 the cloudiest, so the share of clear sky is always the same. `want` moves cloud between latitudes and leaves storms out.
4. **Hand-over** (`wxOut`), two pictures: rank, towers, rain (below 0 = snow), mist | wind east, north, humidity (exaggerated, below 0 in dry slots), high cloud.
5. **Drawing.** Low cloud (`low()`): rank and cloud photographs added as normal numbers and read off the painted maps' tones. In storms the simulation draws the shape (.92), in fair weather the photographs do. Towers, rain, snow, mist, cirrus (fibres along the wind) have passes of their own.
6. **From 260 km up and in map view** flat pictures lit by the shader (`far`); fair-weather cloud fainter there.

| Layer of EVE | Shows | cfg key |
|---|---|---|
| `TPRKerbin-base-layer` | low cloud | `low` |
| `TPRKerbin-cumulonimbus-layer` | storm towers | `towers` |
| `TPRKerbin-Weather-1` | rain, thunder, snowfall's haze | `rain` |
| `TPRKerbin-Snow-Particles-1` | falling snow | `snow` |
| `TPRKerbin-weather-2` | mist | `mist` |
| `Kerbin-Cirrus` | high cloud | `high` |

- **Settings for the player** (`MiniSystemWeather.cfg`, each explained there): `enabled`, `mapWidth`, `cover`, `fairWeather`, `groups`, `highCloud`, `softness`, `mountains`, `height`, `levels`.
- **Sizes** follow the land's rule: small things real, large ones Earth / 4.25 (section "Sizes").
- **Towers' and rain's kind maps run along one quantity, filtered** (2027-01-01; "weird cloud tower artifacts": curtains with straight edges; then "can't you interpolate instead of making everything the same?"). A packed code of base, top and shape must be read unfiltered, and EVE drew every
  texel of a changing one (shape, within km) as a block from foot to top. EVE gives a cloud one number, so: **towers** = the top at that place; one shape (`TOWER` .88: .75 gave mushrooms on stalks, 1 flat drums), base at the camera (hidden in the low cloud). **Rain** = the base there; rain and
  thunder one density (.0015), snow a second row run backwards. Low clouds and high cloud keep their codes. Anything that varies within km must not go into an unfiltered map.
- **Rolling and tall cumulus** (2026-12-31, section "Rolling by the wind"): billows rise at 2 to 12 m/s by the wind; the tall end of low cloud is drawn out (`lift()`).
- **DLSS and cloud motion** (2027-01-01): Retooled copies the clouds' motion vectors into DLSS's buffer, and with a turning camera they match the camera's own (1.00x). No scale fix needed.
- **Pixelation** (2027-01-01): the reconstruction in use is Scatterer's (`Scatterer-EVE/ReconstructRaymarchedClouds`, not EVE's). It takes motion and the limits on history once per block of rays, which in flight draws stair steps. `tools/cloudAccum` replaces its pass with one that sums both smoothly per pixel (Transpiler on EVE's renderer: a Harmony patch on `CommandBuffer.DrawRenderer` never fires). Seen at 300 m/s: steps gone, frame rate the same (53.9 / 53.6); standing, less grain. Looser history limits (gamma 2.5) leave a grid. Not checked: lightning (its masks are left out), map view, storm towers. Test: `tools/cloudAccum/session.py`, `shot.py`, `sheet.py` on `~/KSP-RT`.
- **Upscaling measured** (2027-01-01, 4K, DLSS from 1080p, before `cloudAccum`): grain, storm towers, x1 1.7, x4 2.5, x12 2.6; frame 32, 16, 13 ms. x2 looked as clean as x1 at 18 to 21 ms (48 to 55 fps); x4 clearly better in one view of three. Rolling adds about 5 % grain. At native 4K without anti-aliasing x12 is 12 % grainier than x1, with DLSS about 50 %. Kept at x12 (user not asked again since `cloudAccum`); x2 file: `tools/weather/GpuSaver-x2.cfg`.
- **F1 screenshots hide it:** EVE renders clouds differently when the screenshot key is down (`HandleScreenshotMode`). Read the displayed frame (`KerbinProbe.film`).
- **Tower shape by height, not good enough** (2027-01-01, `tools/weather/tower_shape_by_height.patch`): blends cleanly, but short towers come out as flat drums or mushrooms (towers are far wider than the 3 to 6 km they rise over the deck), and heights barely differ near the equator. Next, if asked: much narrower small towers and new tower profiles in the cfg. Independent shape and height would need a second tower layer (GPU time, unmeasured).
- **Clouds' resolution** is EVE's `temporalUpscaling`; the live game's own mod GpuSaver sets it, x12 since 2026-12-27.
- **Pace** (2027-01-01, user: "make large scale weather much faster ... it makes patterns easier to see"): cfg `pace = 6`. Every `T` is the weather's time, pace x (game time + shift); the sun, mist, ground warmth, snow and dust keep the game's (`K.pace` in `weather.h`). Not checked under time warp.
- **Mist thinned** (same day, "a bit stark"): density .012 -> .005, fading to 8 % at the top. Fog notes below that give .012 are history.
- **Heights** follow the air at each cloud's own place (towers: the top; their base is the camera's): base by dryness, tops by warmth, m above the sea (section "Heights, fog, SPVE's storms").
- **Not simulated:** a middle cloud layer, desert dust and lying snow in the game. SPVE's hurricanes, supercell, tornado and hail are taken out in `MiniSystemWeather.cfg`.
- **Change something:** edit, `tools/weather/build.sh` (offline) and `game/build.sh` (game; `TUNE=1` for the farm only), boot kscale1, look at the globe beside the last version and at a flight view, then a release build (no `TUNE`) before anything goes to the live game.

## Rolling by the wind, taller cumulus (2026-12-31; user: "make clouds roll faster where the wind is higher", "clouds seem to look a bit flat")
- **EVE's shader** (decompiled: `uv run --offline --with unitypy --with lz4`, DXBC, Wine's `D3DDisassemble`) takes the kind's number x (types - 1), samples the noise of both neighbouring types, **each at its own `baseNoiseOffsets`**, and mixes them.
- **Low clouds** (`Roll` in `Weather.cs`): two types, offsets rising at `rollCalm` and `rollGale`; the kind map's most significant digit (8 steps of wind, 4 to 11 m/s) is the share of the fast one. So the table is now base 32 (90 m) x shape 64
  (stored as its square root) x wind 8. Needs the keyword `_SINGLE_NOISE_SCALE_OFF`. In between, two noises are mixed: not a true middle speed, somewhat softer billows. Shadows keep EVE's own material: they do not know the two speeds.
- **Towers:** one speed, by the wind at the camera. Rain and mist as before.
- **Seen** (frames 1 frame apart with 300 m/s): a calm place churns only with `rollCalm` raised (14 % of pixels against 2 % with `rollGale`), a windy one only with `rollGale` (16 % against 4 %). Frame 4.97 ms against 4.92.
- **Flat:** the pattern's clouds reached 3.3 to 3.8 km at the 99th percentile (painted 4.4 to 4.7). `lift()` draws out the tall end only; 97 % of cloud at .48 of the kinds (painted .46), 99 % .65 (.57). Cover untouched, so storms are as before.
- **Traps:** remapping all heights to the painted spread made most clouds EVE's thin low kind: **the cloud shadows vanished**. Judge shadows in any change of kinds. The Sun-facing look changed little; the user has not judged it.

## Commands
```
.venv/bin/python tools/weather/prep.py                  # logs/weather/in_{512,1024}.bin: land, heights, mean winds (climate.py), temperature (air.py). Needs logs/procKerbin/climate.npz
tools/weather/build.sh                                  # logs/weather/weather
logs/weather/weather bench logs/weather/in_512.bin      # ms a step on one thread, every level
logs/weather/weather check logs/weather/in_512.bin      # repeatable? save and load? start from nothing
logs/weather/weather run IN LEVEL DAYS STEP EVERY OUT [SKIP] [knob=value ..]     # knobs: struct Knobs in weather.h
.venv/bin/python tools/weather/draw.py sheet|film|mean ..                        # pictures, video, rain against climate.py
.venv/bin/python tools/weather/closeup.py RUN.bin W FRAME OUT.png                # the painted cloud map ruled by the weather and by mountains, 576 m a pixel
.venv/bin/python tools/weather/fitLat.py 5              # cloudiness by latitude: prints values for Knobs::want, 15 s a round. Beyond -.5 at the equator nothing changes: what is left there is storms
logs/weather/weather mist logs/weather/in_512.bin 3 30  # share of land, shore, sea, space center under thick mist by local hour; cloud base, dust, snow, flashes
.venv/bin/python tools/weather/mist.py RUN.bin W START_DAY OUT.png [LAT LON]     # mist in the valleys over one morning, 576 m a pixel (RUN: hourly frames)
```
Days here are 86400 s.

## Levels (`weather.h`, one thread, plain arrays, no allocation after `open()`)
1. **Rules:** mean humidity, hour of the day, slope against the mean wind. No memory.
2. **Live moisture:** climate.py's water cycle in steps, winds are its means plus 14 lows and 40 tropical swirls on paths that follow from the clock.
3. **Live winds:** two layers of air, quasi-geostrophic: potential vorticity rides on the wind (semi-Lagrangian, cubic), winds follow from it (Fourier along the rows, one tridiagonal solve per wave). Lows, highs and fronts form by themselves
   where temperature falls towards the poles; terrain bends the wind; rain's heat feeds storms. Near the equator this theory fails, so trade winds and tropical swirls stay prescribed (blend at 30 to 44 deg).

Air that has just rained rests for some hours (`spent`): without it the rain belt was one solid ribbon.

**Rain in spells** (2027-01-01; "it is almost always raining at KSC"): it rained there (over .1 mm/h) 96 % of the time, 21 500 mm a year; equator land 42 %. Cause: the trade winds' meeting (`div`, fixed by longitude) and wind climbing a slope never let up.
Now the meeting works only in westward waves (`burst`), and slopes rain only from air over 65 % humidity (`lcl`). After: 16 %, 1450 mm, mostly early afternoon (noon ninth 44 %, night under 1 %); equator land 5 %, 510 mm (climate.py 3873).
Speeding the weather up would not have moved it (6 h shifts of cloud and rain 0 to 3 m/s near the equator before, rain 4 to 6 m/s after; background cloud still 0 to 3). Time-mean cover at the space center .60 -> .38 (150 to 400 km west .29).
Drawn cloud cover keeps its amount (it is a rank), but towers near the equator are far fewer (.19 to .03). Measure: `weather rain logs/weather/in_512.bin 3 130 [burst=..]`.

## On top of every level (`ground()`, `breeze()`; user: "what about mist in mornings? ... and anything else that you could add without pushing my CPU too hard")
- **Mist on land:** the ground cools at night by the game's own day-night swing (`air.py`), less under cloud; mist forms once damp air has cooled enough and the wind is weak, burns off after sunrise. Thick mist on 10 % of the land at sunrise, 18 % of damp land,
  13 % at the space center, 0 by noon. Knob `misty`.
- **Mist at sea:** only where air drifts over colder water (`seaIce.py`'s currents; nearer the equator the cold one is on the eastern side of an ocean). 4 to 6 % of cold sea, all day; tropics .3 %.
- **Mist's shape** is not simulated: `mist.py` fills valleys up to a height over their floor (one fixed map: lowest ground within 10 km), the simulated amount sets how high.
- **Sea breeze** (5 m/s at its peak, from formulas; level 2 and 3), **lightning** rate from tall cloud and rain, **snow** lying where rain falls below 0 C, **desert dust** from strong wind on dry sand, **wet ground** (`fell`), **cloud base** 125 m for every K of dryness: 1180 m
  at dawn, 1900 m in the afternoon (land's mean).

## Measured (Ryzen 7800X3D, one thread, clang -O3, x86-64-v3; median ms a step)
| Grid | Level 1 | Level 2 | Level 3 | Level 3 with 6 other cores busy | Memory |
|---|---|---|---|---|---|
| 512 x 256 (18 km) | .6 | 8.1 | 7.5 (now 11, with fronts, contrast and rank) | 8.4 before the extras | 39 MB |
| 1024 x 512 (9 km) | 2.4 | 34 | 33 | 29 before the extras | 147 MB |

The extras (mist and the rest) cost about 1 ms at 512, 5 ms at 1024.

- One step covers 900 to 1800 s of game time. At 512 with 1800 s steps: next to nothing at 1x, .4 % of a core at 1000x, 42 % at 100,000x. The 1024 grid cannot keep up at 100,000x.
- **Step limit:** 2400 s ran clean over 110 days, 3000 s broke once, 3600 s all the time. Use at most 1800. 600 days at 1800 s were stable (512, before the extras); with them 200 days at 1800 s, no restart. A broken wind restarts the winds instead of reading outside the arrays.
- Two runs are bit-identical; so is a run after save and load (12.1 MB raw floats; not tried smaller). From nothing, rain and humidity settle in 5 to 10 days = 4 to 8 s of work.
- The CPU has an unusually large cache (96 MB): others will be slower, above all at 1024.
- Rain on land against climate.py, order of places: level 2 .72, level 3 about .33 (1 = same). Level 3 on land, before fronts (after: "Large-scale shape of storms"): 1006 mm a year (climate.py 1069), equator 3290 (3873) since `gather`; still far too wet beyond 70 deg (670, 70). The whole planet with its seas gets only half of climate.py's rain (802, 1611).

## Traps
- Mist at sea needs a real chill (`over` above -.5 K): with the land's threshold, damp air alone put mist over all warm seas.
- Lifted air makes cloud only where it is damp (`closeup.py`, `wet`), else dry mountains are clouded too. The slope there leaves out what is wider than 45 km: the simulation has it already.
- Tracing air back along a great circle brings it in from 0.4 km nearer the equator every step: a steady false east wind of 10 m/s. Trace along latitude and longitude.
- The trade winds must not carry the planet's own turning (f) with them: they already contain it.
- Do not "correct" the change of `kd2` with latitude in q: the storms then grow without end.
- climate.py turns its Kerbin once in 32252.5 s (about the solar day); the sidereal day is 28820 s, used here. Not changed there: the land was made with it.

## In the game (`tools/weather/game/`, `GameData/MiniSystem/MiniSystemWeather.cfg`)
```
.venv/bin/python tools/weather/game/maps.py             # PluginData/Weather/{tiles,ground,sim}.bin (after prep.py; the tiles are StockVolumetricClouds' pictures: never in the repo)
tools/weather/game/build.sh                             # weather.dll, MiniSystemWeather.dll, weather.bundle, then testDll.py. OUT=dir elsewhere. TUNE=1: farm commands Weather.state .set .dump .trace .film .time; never in the live game
.venv/bin/python tools/weather/game/testDll.py          # the DLL under Wine: ms a step, sane weather
tools/farm/farmBoot.sh; ~/krpcLab/.venv/bin/python tools/farm/weatherTour.py start|dump|shot|clip|globe ..     # its first lines say how
.venv/bin/python tools/farm/clipCheck.py CLIP.mp4       # jumps between frames, motion
```
- **Thread** (`WeatherThread`): own low-priority thread, level 3 at 512 x 256, steps of 900 s ahead of the game (1800 s when far behind), 11 ms each. Clock: universal time shifted so that the Sun fits. State saved with the game in `saves/GAME/MiniSystemWeather/`
  (newest 12, 2.9 MB each before gzip); a load takes the nearest within 5 days, else makes 8 days of weather from nothing.
- **Pattern, drawn in slices, a set about every second** (`Tracks`, shader passes 1 and 2): cloud photographs in patches 160 km wide, ranked, so that weather and photographs can be added as ranks (`low()`). Each patch and tower has a place of its own that the wind carries on step by step.
- **This moment, every frame, only the sky in view** (passes "Low" to "Mist", "High"): the last two sets slid along the wind and mixed; then cover, hills (cloud upwind, gaps downwind), mist, rain, snow. So it shows the weather one set late (1 s at 1x).
- **EVE:** its materials get our textures after every `CloudsPQS.Update`; its cloud frame turns with the wind at the camera (`GetMainRotationAtUT`, `mainPeriod`), which carries its fine noise along; `SampleCoverage` (rain drops, lightning, wet craft, sound) reads our maps back;
  the wet ground's mask is drawn anew. Layers: base = low clouds, cumulonimbus = towers, Weather-1 = rain (0 fog, 1/4 rain, 1/2 thunder, 1 snow), Snow-Particles-1 = falling snow, Kerbin-Cirrus = high cloud, weather-2 = mist: two kinds that differ in height, so the map sets the height of the mist's top and terrain sticks out.
- Painted maps stay loaded and show until the first set is ready, and in the main menu. `enabled = false` in the cfg, or removing cfg and plugin, brings them back.
- **Skipped, EVE has nothing for them:** desert dust, lying snow.

### Map view, tracking station, orbit (user: "dlss really smears and jitters the clouds ... in tracking station ... it kind of feels like we're back in volumetric clouds v4")
From 260 km up and in every map EVE draws no volumetric clouds, only flat spheres with a picture each (`_MainTex`); ours are `far[0]` (low, 8192) and `far[1]` (towers, 4096), about 170 MB more than before.
- **Smear:** Retooled tells DLSS that whatever stands still in the map's space drifts with the planet's way round the Sun (`TemporalInputs.WorldOrigin`), .07 px a frame at 1x. But the map moves along. DLSS drew the clouds out into slanted streaks
  (contrast along one diagonal 1.33 x the other; now 1.04, as in a clean picture). `Origin` in `Weather.cs` sets that drift to nothing in map view and tracking station, for every planet.
- **Glitter:** the maps had no mipmaps; at DLSS's half resolution specks came and went. Now mipmaps, and a bias of log2(render / screen), which is what Retooled gives all textures, plus one.
- **Flat white:** now lit in the shader (`sunlit`): shadows of higher clouds towards the Sun (six steps over a map of cloud tops), slopes to and from it, and brightness .5, because EVE doubles it and everything thick was plain white. A thin veil ties broad cloud together.
- Drawn in up to 16 bands, one a frame; all at once in fast time warp.
- Costs .3 ms a frame in map view against the painted maps (2.1, 1.8; 2048 x 1152, DLSS 50 %).
- Test: `KerbinProbe.film`/`.grab` with `spin=` turn the map's camera the same way each time, so DLSS can be laid over a film without it (`KerbinProbe.aa mode=0 scale=150`).
- Closer than 2.5 radii in map view EVE hides its clouds on purpose (`mapViewCloudFade` in its quality settings; back from 3.5 radii).

### Shape of towers, sharpness, cover (user: "storm towers look like this now" with mushrooms on stalks; "clouds seem to be rendering at a lower resolution"; "a lot of super clear, cloudless regions, then there are these super overcast regions")
- **Cover below 1:** the painted maps hardly ever reach 1. Where ours did, EVE's noise had nothing to carve and clouds were smooth blobs (`_Shape`: .6 anvil, .95 inside columns, .75 low clouds).
- **Towers:** EVE's kind 1 is a column, 1/2 only an anvil, 0 trails. Ours reached 1 only in the middle: a stalk. Now a wide column with an edge some km wide to carve from (`high`), and a profile of our own in `MiniSystemWeather.cfg` (foot, waist, top). Density .003: at .009 columns are blue-black.
- **Rays:** the live game's own mod GpuSaver set EVE's `temporalUpscaling = x16` (x12 since 2026-12-27), kscale1 has the default x9. Fine contrast against all rays (x1): x8 95 %, x9 93, x12 91, x16 86; x9 has teeth on edges, with painted clouds too (EVE spreads its rays in a good order only at x12, x16, x32);
  x12 flickers like x9, x16 a fifth more. 5.84, 5.67, 5.57 ms a frame for x9, x12, x16 (1152 x 648). So x12.
- **Cover** (these numbers are history: "Against Blackrack's own map", "Storms whole again"): 29 % of squares 37 km wide had no cloud, painted 1 %. Now 4 %, mean .65 (painted .57), overcast .31 (.17; whole storms are): `fairWeather` where the simulation has none, and `groups`: swirling noise some hundred km wide, taken where and when a patch was born (`Mood`), so the wind carries it. Only in fair weather (next section).
  Thin cloud counts in these numbers: look at the globe too (tracking station from 950 units; closer than 3.5 radii EVE may hide clouds).
- Farm: `Weather.kind` (a tower kind's density, noise, profile) and `Weather.shader` (another bundle) work while the game runs; `KerbinProbe.rays up=x12`. kscale1 needs about 12.5 GB of graphics memory and is refused above that: `kspfarm set kscale1 --res 1152x648 --setting TEXTURE_QUALITY=1`, and back.

### Large-scale shape of storms (user: "the storms that are generated don't seem to have a lot of coherent large scale structure, fix that")
The simulation's humidity always had commas, spirals and dry slots; three things hid them. Look first with `Weather.dump`, then compare `air.raw` (what goes in) with `low.raw` (what is drawn), as globes: that showed the cause at once.
- **Cloud from humidity saturated** (`clouds()`): now also its contrast with the mean 200 km round it (`surround()`, knob `crisp`).
- **No fronts:** the two layers' warmth is smooth. `mild` is warmth that the low air carries along; winds sharpen its edges to lines (`fronts()`), where low air gathers: cloud, rain, a row of towers. Weak in frigid air, or the poles drown in rain. Knob `line`: at 4e-5 fronts turn stringy.
- **Tropical swirls** have two spiral arms that turn (`waves()`, knobs `arms`, `cyclone`: how strong the strongest get).
- **The drawing hid the rest:** cover was capped at 63 % and dry slots filled with 25 to 42 % of scattered cloud, plus random groups. Now nearly full cover in storms (varied in thickness by the pattern, or it is flat white), groups only in fair weather, thinner scattered cloud, none where air is drier than its surroundings
  (the humidity handed to the shader is exaggerated for that and can be below 0).
- **High cloud** (`cirrus`, was simulated but never shown) spreads from storms and fronts: cfg `highCloud`, layer: next section. It took the channel of the ground's warmth; snow is now rain below 0.
- Towers stand on at most about two thirds of their places, so that lines and arms are rows of storms, not one wall.
- Costs 2 ms a step (11 instead of 9, on its own thread). Rain on land 1393 mm a year (climate.py 1069; was 1006), whole planet 1213 (1611; was 802), agreement of places on land .38 (was .33). Mist as before. 90 days at 1800 s without a restart.
- **Saved weather of the older version is not read** (a field more): 8 days are made from nothing, 4 s, once. The loader used to fill short files up with zeros and take them: it now wants the exact length and tries the next nearest file.

### Still spotty; cirrus (user: "lots of great storms on the black and white storm map but in game it still feels spotty. Also are you simulating cirrus clouds, and other layers separately?")
- **EVE's `Kerbin-Cirrus` still showed the painted map of the low clouds** (StockVolumetricClouds has no cirrus map of its own), specks at a third of full strength over our storms. Now role `high`: map 4 and far 3, shader `cirrus()`, passes 12 and 13. Its `_MainTex` was read as one channel; the cfg makes it a full picture.
- **A pattern cut at a level makes spots of any partial cover.** Where the simulation has thick cloud (`solid()`), its own field now draws the shape and the pattern only frays edges and varies thickness. At gain 2.2 and pattern .5 storms are flat white, at 1.6 and .8 a little spotty: 1.8 and .68.
- **Cirrus** is drawn out into fibres along the wind (only cirrus: the user does not want low clouds stretched). It follows the low wind between two steps of the simulation; the simulation itself carries it on the upper wind.
- **What is simulated:** low cloud, towers, high cloud, mist, rain and snow each have their own field; low and high ride on two different winds. No middle layer (altocumulus, altostratus).
- In flight 5.56 ms a frame against 5.13 painted (3 x 6 s each, 1152 x 648, x12). About 60 MB more graphics memory (by size).

### Clear structure, not all overcast (user: "Look at Blackracks map. Or your own. It has clear structure, but it's not all overcast.")
**This section replaces the cover numbers and `solid()` of the two sections above.**
- **What the painted maps do** (Blackrack's and ours have the same tones): half the texels under .23 cover, a tenth over .8. Structure is tone: dense only in the middle of storms and fronts, broken cloud round them, open sky between. Ours had .31 of the planet overcast.
- **Cloudiness as a rank** (`rank()` in `weather.h`, field `tone`, handed over in place of low cloud): 0 the clearest place, 1 the cloudiest, so there is always as much clear sky however damp the planet gets. `even` .6 takes out part of the difference between latitudes, or the poles are one sheet.
- **Drawing** (`low()`): rank and pattern as normal numbers (`bell()`), added, read off the painted maps' distribution. Storms: weight of the simulation .88 (`_Sky.z`). Fair weather: contrast 1.6 for the pattern (`_Sky.y`), or it is an even haze.
- **Clusters:** the 600 km tile, blurred to 13 km and as much stronger, gathers fair-weather heaps in groups 20 to 70 km wide.
- **From afar** thin cloud hardly shows (.3 of cover a tenth, .55 a half), as in our painted picture of the planet.
- **Result**, squares 37 km wide (said 150 before, wrongly): mean .57 (painted .57), overcast .19 (.17), nearly clear .03 (.01). Different from the painted maps: more cloud at the equator (.34, .18), less at 60 to 75 deg (.35, .63): that is where the simulation has its storms.
- In flight 5.50 ms a frame against 5.12 painted (3 x 6 s each, 1152 x 648, x12). At 1000x the largest change between frames is 1.2 x the median. Step 11.4 ms.
- Map pictures and globes: longitude of a texel is `u = .75 - lon / 360`; with .25 everything is half a planet off.
- Not done: comparison with satellite pictures of Earth (user's idea; NASA's site needs the user's OK in the app's browser).

### Against Blackrack's own map (three moments over 1.2 days, after the tropical storms were made smaller)
| | Blackrack | Our painted | Live |
|---|---|---|---|
| Mean density | .32 | .32 | .30 to .32 |
| Sky with cloud (density over .15) | .57 | .57 | .54 to .56 |
| Squares 37 km wide: clear (< 10 %), overcast (> 98 %) | .19, .24 | .09, .17 | .11 to .14, .18 |
| Squares 150 km wide: the same | .07, .13 | .00, .08 | .03 to .06, .06 |
| Mean density at 0-15, 15-30, 30-45, 45-60, 60-75 deg | .18 .19 .32 .49 .65 | .17 .19 .31 .50 .64 | .34 .22 .30 .35 .36 |

Totals matched, latitudes did not. **Now** (user: "Yes."): knob `want[6]`, how much cloudier each belt of 15 deg is made, fitted by `fitLat.py` (offline density a few hundredths above the game's). Two moments in the game: .22 .19 .30 .48 .58
by latitude, sky with cloud .55 to .57, 37 km squares clear .11 to .13, overcast .21, 150 km squares .04 to .05, .12 to .13. A little more cloud at the equator than Blackrack on purpose: Earth has a rain belt there. The price: storms at the equator are smaller and look more scattered.

### Storms whole again (user: "Storms feel incoherent again")
Making the equator clearer by latitude had lowered everything there alike; storm cores fell into the range that is drawn as broken fair-weather cloud.
- **`rank()`:** where a latitude is to be clearer (`want` < 0) only what lies round the storms is lowered (from .2 to 1.2 standard deviations over the latitude's usual); where cloudier, not the clear gaps. More than `want` -.5 at the equator changes nothing any more: what is left there is storms.
- **`pattern()`:** the wide random pattern counts half in storms (was .65). At .1 the small tiles' repeats show as ripples near the poles. Weight of the simulation in storms .92 (was .88).
- **From afar** fair weather's heaps are drawn at .6: they are smaller than a texel. As white as storms they hid them. EVE blends near and far clouds, no jump seen between 245 and 290 km.
- **Result:** mean density .33 (Blackrack .32), by latitude .25 .20 .30 .49 .60 (.18 .19 .32 .49 .65), 37 km squares overcast .28 (.24), 150 km squares .17 (.13). At 1000x the largest change is 1.3 x the median. In flight 5.87 ms a frame, painted 5.85 (2 x 6 s each).
- After any change of cover: look at the globe beside the last version, not only at the numbers. The numbers had matched when the storms fell apart.

### Sizes (user: "We should follow the same rule as land. [S]mall things get real scale, large things are scaled with planet")
Same rule as `procPlanets.md`, "Size of features". Kerbin's radius is 1500 km, Earth's 6371: large = Earth / 4.25.
| | Here | Earth | |
|---|---|---|---|
| Heaps, cells, cloud streets (tiles) | 2 to 8, 9 to 21, 9 km apart | about the same | real |
| Cloud heights, wind in m/s | real | | real |
| Low and high in the middle latitudes (one wave) | 1180 km, 5 to 6 round the planet | 5000 km by share of the planet | scaled |
| Fronts, across | 50 km (90 % under 134) | 210 km by share | scaled |
| Tropical storms, centre to strongest wind | 70 to 130 km, cloud some 280 km across | 300 to 550 km by share | scaled |
- **Tropical storms broke the rule:** 130 to 260 km, cloud some 700 km across (3000 km on Earth). Now knob `swirl` = 100 km, 40 of them instead of 18, turning twice as fast (same wind on a smaller circle).
- The largest dense pieces in the tropics are the rain belt; it goes round the planet on Earth too.
- `ld` (200 km = 850 on Earth) was right. At 170 the waves are 1090 km instead of 1170: not worth a change.
- Rain as before (1082 mm a year over a 40-day run, 1031), 90 days at 1800 s without a restart, runs and saves identical, 1000x without jumps.
- Saved weather keeps the old big storms' damp air for some days; it is still read.

### Heights, fog, SPVE's storms (user: "Remove spve storms, we have our own. Make sure mist is realistically thick. What about varying cloud heights, driven by temperature?"; "Isn't 17km a little high?")
- **SPVE's storms** (two hurricanes, supercell, tornado, hail; notes before this called them StockVolumetricClouds') ran on a timetable, the supercell a quarter of the time. Deleted in `MiniSystemWeather.cfg`.
- **Heights** (`Heights()`, `Place()`, `Draw()` in `Weather.cs`; `wxHeights` in the library, mean over some 60 km; cfg `levels`, 0 = fixed). Every cloud has the heights of its own place ("could you make distant clouds use how high they are?"): one height for all was off by 390 m (base) and 260 m (tops) within 200 km.
  EVE has one height for a layer all round the planet, and reads what stands at a height from a table (`DensityCurve`) by the kind map. So our kind maps (R16, `code()`) hold base, top and shape in one number, the table (pass "Table", 16384 wide) has a column for each, and the layer reaches from the lowest base to the highest top in view. The sums for shadows likewise (pass "Sums").
  - The kind map **cannot be filtered** (a mean of two numbers is another cloud), so neighbours are 1.1 km squares: too few steps, or a shape with fine detail, are cliffs along the squares, seen when looking along them. Hence most steps for what shows (low clouds 70 m of base and 256 shapes, towers 100 m of top) and `tall()`, a mean over 4 texels.
  - All kinds of a layer now share one noise (`MAIN_KIND`). Some 240 MB more graphics memory.
  - Base: 125 m for every K the air has to cool, + 250 m for mixing: 600 to 800 m over sea, 1100 to 2100 over land, above the **sea**; at least the ground (its mean over the cell) + 400 m. EVE's was 1750 everywhere. Rain, snow and lightning start there.
  - Tops of storms: 6800 m + 147 m for every degree C, 5 to 11.5 km. **Kerbin's air is not Earth's:** it stops cooling at 9 km at every latitude (read from the game), so Earth's 17 km in the tropics is wrong here. Air rising in the game's own air, 5 to 10 % a km of outside air mixed in:
    11 km at the equator, 9 at 20 deg, less beyond; without mixing 9 at 40 deg, 5 to 6 at 52. EVE's 11.45 km was right for the tropics only. Cirrus moves with it; low clouds are shallower in cold air.
  - Lightning is made only inside the layer of rain: `Place()` moves its starting height, too.
- **Storm walls** (user: "looks too smooth for a proper storm"): EVE's noise carves only where cover is between some .05 and .7. Cover and kind both changed at the same edge, and ripples in the 2D map became flutes from bottom to top. Now the kind changes at the foot of the wall, cover climbs behind it over some km, the ripples are weaker and the noise is 2500 m instead of 6000.
- **Never build over a running game's plugin:** `csc` wrote into the open DLL and the game crashed; `game/build.sh` now puts a new file in its place.
- **Fog:** the shader's density is extinction per metre, so sight = 3.9 / density where cover is full. It was .0022: 1.8 km, haze. Now .012: 330 m; thin mist a few km (valley fog on Earth: 100 to 500 m). Sky light 1.5 instead of .6, or thick fog is dark brown; steps of 100 m instead of 500. Black at night, as it should be.
- **Weather stood still after loading a save up to 5.5 h later:** the plugin took the jump for time warp, sent the simulation 7 days ahead, and it cannot go back. In the live game since the first version. Now more than 600 s (or 4 x the warp) is a jump, and a gap of over 2 h between steps starts it again.
- **Cost:** own heights against fixed ones: none measured (6.17 and 6.23 against 6.27 ms, at 7 km, 25 km from a storm), new walls neither (6.25, 6.31 before); `tall()` made one view over a full deck .3 dearer (5.38 against 5.05). Not measured: against the version before the table (the farm had no room). Fog .15 ms inside it (6.96, 6.81); 1152 x 648, half textures. Pictures: `logs/weather/game/{heights,fog}.png`.
- A line of bright specks at the lower edge of the picture where trees cross it: there without any mist too, not from the weather.

### Measured (kscale1 alone on the farm, 1600 x 900, RTX 5070 Ti, no frame cap; mean ms a frame, live against painted maps)
| Ground | 12 km up | 150 km up | Map view |
|---|---|---|---|
| 6.8 / 6.9 | 7.7 / 7.6 | 7.2 / 6.6 | 2.8 / 2.8 |

About .5 GB of graphics memory by the sizes of the textures. Clips (`logs/weather/game/clip_*.mp4`): ground 1x, 50x, 1000x; flight at 4.5 km; globe and flat map at 1000x and 10,000x. No jump in the sky in any. At 1000x the ground can turn wet within one frame (20 s of rain).

### Traps
- **`weather.dll` has no C runtime: nothing runs a static object's start-up code.** Knobs were set at build time by luck; with the first array among them (`want`) clang left that code to run at the start, all knobs were 0, the weather not a number, and `rank()` used it as a place in memory: the game crashed.
  `wxOpen` now sets the object up itself, `rank()` leaves such fields alone, `reset()` clears every field (a restart used to keep rain that was not a number, so the weather never healed). `build.sh` now runs `testDll.py` every time.
- A crash of the farm's game: `~/kspfarm/.kspfarm/crashes/*/Crash_*/crash.dmp` holds registers and stack of the thread; the module and offset name the function.
- **`-fstrict-aliasing`**: clang leaves it off for the Windows target; without it 36 of 39 loops ran one number at a time (42 ms a step instead of 9).
- A patch's place must not be "wind now x age": the wind changes a little and every cloud jumps by kilometres. Hence `Tracks`.
- Hills hold their clouds while the air moves on. In a map that only turns with the wind between two drawings they slide off and snap back; so hills are done every frame.
- `ComputeBuffer.SetData` counts elements of the array, not of the buffer: cells as pairs of uint need twice the count (the south had no pattern).
- `KSP.log` is written late and loses its end when the game is stopped: look for "first maps shown" in `Player.log`.
- `KerbinProbe.hop` keeps holding the probe after a reload, and then there is no time warp: `height=0` first (`weatherTour.py start` does it).
- Checked too: quicksave and quickload in flight (loads the saved state), 100,000x (stays ahead, 14 days without a wind restart), space center and tracking station; no exception of ours.
- Not tested: 3200 x 1800 and more, a long session, other graphics cards.
- Other mods (2026-12): Kerbal Weather Project (MIT) plays back a climate model for stock Kerbin, no clouds; Windy makes wind by terrain, clouds only planned; none found that drives EVE.
