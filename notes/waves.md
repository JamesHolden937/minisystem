# Waves

Not begun as a build of our own. Here: what exists, tried 2026-12-31 (asked: "check this out, especially the ocean and weather ... could also be single prompt low effort slop").

## Natural Ocean 0.4.3 and Natural Weather 0.9.1 (IshiakiZ, CC BY 4.0: credit and link)
Sources with shaders: `logs/waves/ref/` (not in git; commits dd4b673, 7742010, Keystone 800bf13). The forum page is behind a bot check and was not read; READMEs and code were.
Tried in `~/KSP-RT` with Keystone 0.17.0 at 4K, then taken out again; the live game was not touched. Pictures: `logs/waves/`. Neither is installed.

**Verdict: not slop, but not ready for our Kerbin.** Much of it reads as written by an AI, but over months, with measurements and cited physics. The author tests on one Windows PC.

### Natural Ocean: the open sea is good, the coast fails
- **Good:** real wave shapes from calm to storm (wind 4 to 20 m/s: waves 1.9 to 6.8 m), breaking crests, spray; starts on Retooled without errors of its own.
- **Fails: foam on shallow water.** All of our shelf turns white, at the space center out to a hard edge, with squares of different white seen from 6 km (`shelf.jpg`); not a start-up effect, still there after 25 s (`surf.jpg`). `Foam fade speed` 3x with `Whitecaps` 0 leaves proper lines of breakers (`foam.jpg`, bottom left). Probable cause: our coasts are far flatter than stock's, so waves break over hundreds of metres and foam never clears. Not proven.
- **Also:** foam is lavender; the Sun's glint burns out; a dent in the water round a craft held in place; a narrow strait gets ocean swell, because swell is drawn by lot for each 20 degrees and day, and the wind always has 400 km of open water.
- **Cost:** +1.0 to 3.5 ms GPU (one pair of 2 s for each view, so rough), least at sea, most at the shore. On Retooled Scatterer's hidden sea goes on being worked out; stopping it (`NaturalOcean.OtherSeas.OnRetooled = False`) saved .9 ms there and the picture stayed whole.
- **Needs wind:** through Keystone's `IWeather`; without a provider a fixed 4.6 m/s. Ours can answer (`Weather.WindAt`); `Seeing` must be set, or Natural Light fills the world with fog.
- Not checked: motion, floating craft, under water, rain on water, night, other bodies.

### Natural Weather: not to install, some parts to learn from
- Its weather is noise and formulas by place and clock, its cloud cover a map of stock Kerbin. Ours simulates winds, fronts and storms on our own Kerbin.
- Fair weather looked like ours with haze added; the chosen storm had hard cut edges and a sky too dark between clouds (`sky_*.jpg`). About 0 ms in fair weather, +1.4 to 2.2 ms in the storm, about 1 GB more graphics memory. It hides EVE's clouds, thus ours, and pushes craft by default.
- **Worth learning from** (read 2026-12-31, not tried one by one; credit if used), in the order proposed:
  1. **Keystone's `IWeather`** (`Provider.cs`): one interface for wind, rain, cloud shade. With ours behind it, Natural Light (installed) can dim by storms and Natural Ocean gets our wind. `Seeing` must be filled in; `SunDimmed` guards against dimming the Sun twice.
  2. **Wind on craft** (`Aero.cs`): three Harmony patches take the wind off the airspeed of drag, wings and control surfaces; sampled once a physics step per craft with its change across the craft; none while packed; stands aside for other mods' wind.
  3. **Gusts** (`Gusts.cs`): von Karman's spectrum as a field frozen into the air, 4 m to 2 km, the same for craft, smoke and rain at any point and time.
  4. **Lying snow** (`Snow.cs`): balance of snowfall and thaw over three days at eight heights; ours has snowfall and temperature already, and our ground shader a snow line it could move.
  5. **Light inside clouds** (`Skies.cs`, `skylight.glsl`): light spreads through the cloud like warmth, worked out on a grid. Would need EVE's cloud shader replaced: only as an idea.
  6. Small: thunder from the shape of the flash, delayed by distance; dust devils; launch go / no go.

## What to use for our waves
| From | What |
|---|---|
| `Spectrum.cs` | wave energy by wind, fetch, depth (JONSWAP, TMA) and swell |
| `Waves.cs` | 8 patches of 1800 m to .28 m on two threads, each laid twice, turned, so no grid shows |
| `Seabed.cs`, `surfAt` in `ocean.glsl` | time to the shore from the depth: crests swing round to lie along the beach, steepen, break, run up the sand |
| `Foam.cs`, `oceanfoam.glsl` | foam that is remembered and drifts with the water |
| `Floating.cs` | craft ride the waves without a splashdown at every crest |

**Proposed:** change Natural Ocean rather than begin anew (8000 lines that already deal with Scatterer, haze, horizon, under water): 1. foam in the shallows, 2. swell and fetch from our weather and coastlines, 3. glint and foam colour under our Natural look, 4. Scatterer's sea stopped. The `.shader` files are there to be built with Unity as our ground's are. Not tried.

## Tools (`tools/waves/`, with `LIGHTLAB_KSP=~/KSP-RT`)
`build.sh KEYSTONE_DLL` (WindProbe: wind and rain at will, clear coasts by our weather; needs our **installed** weather plugin, the copy's own is a build without `Weather.Me`), `try.py VIEW:WIND..` (on and off), `surf.py`, `foam.py`, `shelf.py`, `sky.py` (against Natural Weather). Put the mods and `WindProbe.dll` into the copy's GameData first; set `online = False` in `Keystone/PluginData/Keystone.cfg`.
