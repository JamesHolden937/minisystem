# minisystem

KSP 1.12 Kopernicus/ModuleManager patch that shrinks the stock Kerbol system. Heliocentric speeds
and transfer dv stay stock.

Read `HANDOFF.md` first; rewrite it last (`~/.claude/docs/handoff.md`). KSP rules: `~/.claude/docs/ksp.md`.

- **2026-12-19: everything x2.5 (`SIZE`, TPR `Scale = Quarter`; F, G, H unchanged relative to `data/live/bodies_quarter.json`), terrain similarity / noise retune in `tools/terrainScale.py`.** See HANDOFF.md. Numbers below are in unscaled units.
- **2026-12-03: F = 0.02 (boost 1.2), Gilly and Minmus are near bodies (`NEAR`, `layout.near()`: heliocentric, home planet's SMA, tilted near-circular relative orbit, dv tuned to the stock moon's), Mun x0.48, Jool moons tilted (`MOON_TILT`).** Not verified in game. Older F / Gilly / Minmus numbers below are history.
## Current design (`tools/config.py`, the one place the factors live; `tools/layout.py` derives every moon's orbit)
- **2026-11-26: F = 0.0237, Mun at x0.42 (`H_PARENT`), Gilly SOI x0.88 of the floor (`FLOOR_RELAX`)** (user: Mun closer, then
  shrink as far as possible with reasonable SOIs). Kerbin year 178222 s (8.25 d), G = 1.5 F = 0.03555. Verified on mini0.
  `check.py` min F: 0.023653 (stock block). Binds: Gilly in Eve (1.001-1.002), then Gilly/Minmus floors, Moho 8 Sun radii
  (stock block only, x1.006, F-independent), Minmus at Mun 1.07, Mun in Kerbin 1.19.
  Eclipses (new moons, total): Mun 27 %, Ike 37 %. `dvAll.py` vs unpatched: Moho +20 %, Eve -11 %, Duna +0 %, Dres +18 %,
  Jool +6 %, Eeloo +22 %. Mun 1010 m/s after a westward launch (+~354 on ascent, estimate: 1364) or 1605 prograde; unpatched 1134.
  Gilly (7.24 Mm, SOI 29 km) 954 aligned, 2199 full 90 deg. Mun SMA 5.04 Mm.
  **Numbers for F=0.03 or Mun x0.5 in the bullets below are history.**
- **Retrograde planets** (`RETRO_PLANETS` = Eve, Duna, Jool, Eeloo; user, 2026-12-02, every other planet): same ellipse and epoch position, flown backwards via `layout.oriented()`
  (i -> 180-i, LAN+180, argpe -> 180-argpe, M -> -M). Eeloo goes with Jool: Jool alone sweeps through Eeloo's SOI (closest 0.5 SOI sums at any phase); both flipped keep the
  tuned phase (Jool-Eeloo 4.73 SOI sums). `check.py` ALL OK, `genPatch.py` regenerated, **not yet verified in game, not yet deployed**, `dvAll.py` not retro-aware. Transfer dv to a
  retrograde planet from Kerbin: ~21 km/s from LKO plus a similar capture (estimate); between retrograde planets cheap.
- **Planet tilts** (`PLANET_TILT`, user, 2026-12-02: harder within-group transfers, each <= 10 deg): Moho, Dres, Eve, Duna, Jool, Eeloo at 10 deg, LANs from `tools/tiltPlanes.py`; Kerbin 0.
  Mean relative inclination inside the groups 4.9 -> 15.1 deg (min 10). check.py ALL OK, verified on mini0 (0 mismatches), installed live 2026-12-02, not looked at in game.
- **Jool moon tilts** (`MOON_TILT`, user, 2026-12-03): Laythe 28, Vall 18, Tylo 28, Pol 33 deg (Bop stock), each its own LAN; all Jool-moon hops >= 1.15x stock (`sim/precomputeMoonPairs.mjs`). Not verified in game.
- **Retrograde moons** (`RETRO_MOONS` = Laythe, Tylo, Pol; user, 2026-12-02): Jool's moons alternate inner to outer. Closest approaches unchanged (check.py ALL OK). Same-lane hops
  (Laythe-Tylo, Vall-Bop) cheap; neighbours ~8 km/s (estimate). Not verified in game.
- Dv to low orbit and the notes below were written at **F = 0.03**: planet SMA x F, Kerbol GM x G.
  Heliocentric speeds are x1.22 of stock (no longer stock). Every period is x sqrt(F^3/G).
  Moon reach limit `MOON_MARGIN` is 0.95 (user). Eve's synchronous orbit is outside its SOI; accepted.
- **Kerbol radius x F x SUN_FACTOR (2.0)**: the Sun looks twice as large (user's choice, 2026-11-25). Moho is 36 Sun radii away in the TPR
  setup (8 in the stock setup, the check's limit). **sunAU x F** keeps the lens flare and flux stock.
- **Mun retrograde** (`MUN_RETROGRADE`, user, 2026-11-26): same plane, flown backwards (inc 160, LAN 180, mean anomaly
  mirrored, so the epoch position is unchanged). `tidallyLocked` only spins prograde, so it is `false` with a negative
  `rotationPeriod`; the face towards Kerbin is the same (`tools/farm/munFace.py`, needs a loaded save). LKO-to-Mun-orbit is
  1048 m/s after a westward launch (~+330 m/s on ascent, estimate, not simulated) or 1531 from prograde LKO; unpatched 1134.
  `dvAll.py`'s Mun "aligned" column assumes the westward launch.
- **Mun tilted 20 deg** (`MUN_INC`): its shadow reaches Kerbin at 24 % of new moons (100 % at 0 deg; 16 % at 30, flat beyond);
  the umbra is 149 km radius with the larger Sun (174 before). dv cost: ~0 if launched into Mun's plane, up to ~120 m/s plane change at transfer apoapsis.
- **Moons**: SMA x H = 0.5 for every planet, Jool's included (the user chose to keep Jool at 0.5; `H_PARENT` can override per planet,
  and Jool's moons would fit at x1.0 here: Pol 1.54 slack). Moon SOIs scale with their SMA. Planet SOI = a*(m/(G*M))^0.4, so it scales as F*G^-0.4 = F^0.6.
- **SOI floor** (user, 2026-11-25): every SOI reaches a body radius above the highest terrain, SOI >= 2R + peak (`data/live/peaks.json`,
  from `tools/dumpPeaks.py`, TPR terrain, used for both blocks). No manual `sphereOfInfluence` (user: no broken physics);
  `layout.py` sizes the orbit instead. Only Gilly and Minmus need it (x1.005 headroom).
- **Minmus orbits Mun** (`referenceBody = Mun`), 30 deg: periapsis 450 km, apoapsis 640 km (e 0.174; user chose eccentric over a higher PE).
- **Science bands** (user, 2026-11-26: every body keeps space low and space high): thresholds are unpatched values, read in
  mini0 into `data/live/science.json` (TPR; also used for the stock block). `check.py` requires SOI altitude > threshold.
  At F=0.03 the closest is Minmus (x2.3), then Gilly (x3.3). TPR's hidden TheMagicBoulder has no high space (SOI altitude
  3 km, threshold 6 km; the patch doesn't touch it). The Sun's threshold is 1 Gm (not scaled): low solar space reaches past Duna.
- **Gilly**: circular, 8.23 Mm, 90 deg (user, 2026-11-26; was 65). Its reach is 0.936 of Eve's SOI (limit 0.95): it binds,
  F can't go below ~0.0292. Inclination changes no `check.py` row.
  Dv (`tools/dvAll.py`, optimized multi-burn, every body; ignore older single-burn or hand figures): aligned 1043 m/s,
  full plane change 2132 (unpatched 1266).
  A 12 % smaller SOI was modelled, not applied: F floor 0.0237 (Mun in Kerbin's SOI; Gilly reach slack 1.002 there),
  SOI 9.2 km above the peak, aligned dv 1094 at F=0.03.
- **Eeloo mean anomaly 4.362** (stock 3.14): Jool-Eeloo are in an exact 3:2 resonance and their orbits cross, so the geometry
  repeats. This phase lifts the closest approach from 2.36 to 9.4 SOI sums at F=0.2 (`tools/phaseEeloo.py`).
  Needs both bodies' stock `epoch` and the same F.
- **CommNet** (`MiniSystemComms.cfg`, generated): antennaPower < 1 Mm unchanged, 1 Mm-1 Gm x H, >= 1 Gm x F (also Serenity's
  `ModuleGroundCommsPart`). Planet sizes don't scale, so low-orbit links must not shrink. The DSN levels (2/50/250 Gm) are scaled by the
  save's `DSNModifier` = F, which no cfg can set: `tools/setDsn.py SAVE_DIR` (backs up, game closed). Verified in the ModuleManager cache
  only; not measured in flight, and DSNModifier's effect is from the game's difficulty option, not tested.
- **Ike tilted 30 deg** (`IKE_INC`, user's choice): Duna's total eclipses drop from 100 % to 38 % of new moons. Plane change at Ike's
  434 m/s orbital speed is up to ~225 m/s if not launched into its plane.
- `tools/eclipses.py` simulates total-eclipse frequency per moon. 2026-11-25: Mun 23 % of new moons (after the 20 deg tilt), Ike 38 %
  (Duna; was 100 % every 1.1 d before the 30 deg tilt), Gilly 0 % total (smaller than the Sun, annular only), Laythe/Vall/Tylo 100 % on Jool.
- `tools/check.py` checks every constraint, each with a `slack` (margin/limit, >= 1 passes). `tools/sweepF.py` ranks them across F.
  At F=0.03 the tightest F-dependent rows are Gilly in Eve (1.02) and Mun in Kerbin's SOI (1.15); Gilly fails below F ~ 0.0292.

## Facts the design rests on
- Sunlight physics is automatic. Kopernicus sets luminosity from the home body's live SMA
  (`LightShifter.cs`), so Kerbin stays at 1360 W/m^2 and the ratios are stock. Not measured in game.
- Kerbin's stock `rotationPeriod` is a *solar* day (`solarRotationPeriod = true` in the template), and the
  game derives the sidereal period from the year. TPR writes 21549.425 there, which the game also reads as a
  solar day, so the live game's day is 21549.4 s, not 21600.
  The patch sets `solarRotationPeriod = false` plus the sidereal period that keeps the *measured* solar day:
  stock 21349.47 s, TPR 21300.24 s.
- The stock tidally locked moons are Mun, Ike, Laythe, Vall, Tylo, Bop and Pol. The patch sets
  `tidallyLocked = true` and their new orbital period. Gilly and Minmus keep their stock spin.
- Kopernicus's stock bodies take their values from templates (System.cfg's `Orbit` has only
  `referenceBody`), so the patch writes absolute values with `%key`, never `*=`.
- dv effects (tools, stock data):
  - `minisystem.py`, `moonDv.py` and `moonDvAll.py` compute transfer dv.
  - Moons at H = 0.5: the Mun gets -5 %, Ike -2 %. Jool's moons +1 to +9 % (Laythe/Vall +8-9 %). Minmus and Gilly are not in `moonDvAll.py`'s model;
    by hand (Hohmann + capture): Minmus ~+5 % coplanar (+22 % worst case with a 30 deg plane change in a circular orbit),
    Gilly ~-17 % coplanar, +9 % at 60 deg.
- The KSP wiki (Anubis) and Fandom (Cloudflare) block bots. The game is the data source:
  `tools/dumpBodies.py [port] [out]` over kRPC.

## TPR in the live game (cause of the first failed install, 2026-11-06)
- TPR's `StockKiller` deletes the stock bodies and re-adds them with explicit values in `FOR[Q_TPR]`,
  which runs after `FOR[MiniSystem]` and wiped the patch. The patch now runs in `LAST[MiniSystem]`.
- It has one block per setup: `:NEEDS[!TPR]` from `data/bodies.json` (farm base) and `:NEEDS[TPR]` from
  `data/live/bodies.json` (dumped from `~/kspfarm/minisystem/live0`, a reflink copy of the live game
  without MiniSystem).
- TPR's bodies differ from stock: Sun radius 58.15 Mm (stock 261.6) with mass set via `geeASL` (the patch
  deletes geeASL/mass and sets gravParameter), GMs about 0.1 % off, and an extra hidden body,
  TheMagicBoulder, orbiting Ike. Moons of moons are left as they are.
- When the live mod list changes, re-dump live0 *without* MiniSystem and regenerate.

## Build, test
- `python3 tools/genPatch.py` writes `GameData/MiniSystem/MiniSystem.cfg` from `config.py` + `data/bodies.json`.
  It is generated: never edit the cfg by hand.
- Test instances (own farm dir, never krpcLab's), started with `kspfarm start mini0|live0` (skill `kspfarm`):
  - `live0` is a reflink copy of the live game (all mods). It is the one that matches what the user sees.
  - `tools/farm/mini0.toml` (a `kspfarm create` recipe; `kspfarm rebuild mini0` repeats it) builds `~/kspfarm/minisystem/mini0` (kRPC 50200) with the patch symlinked in.
  - `kspfarm stop mini0` stops it. Both share a wine prefix and kRPC port 50200, so only one runs at a time.
- Then dump and verify: `BASE=<pre-patch dump> python3 tools/verify.py <patched dump>` (exit 0 = every value as designed).
  `BASE=data/live/bodies.json tools/check.py` checks the TPR setup.
- Deployed copies: the live game and the krpcLab farm (`miniSystem.sh`). Re-copy and re-run both after regenerating.
  **2026-11-26: the live game has the F=0.0237 patch** (and its save has DSNModifier 0.0237); the krpcLab farm still holds F=0.2.
- Trap: the farm's `base/` has Kopernicus 1.0.247 without `KSPTextureLoader`, so **Kopernicus doesn't
  load there** and the game is stock. the recipe copies Kopernicus, KSPTextureLoader and BurstPQS from
  the live install.
- **Installed in the user's game** (2026-11-06) as a *copy*: `/home/holden/KSP-Retooled/GameData/MiniSystem`.
  After changing the patch, re-copy it there too. Saves from before the install are in `backups/`.
  To uninstall, delete that folder and restore the saves.
- **krpcLab's farm runs this patch** (since 2026-11-06, `~/krpcLab/testInstances/miniSystem.sh`, a pinned copy).
  After changing the patch, re-run it with the farm stopped and re-verify. Its notes say "MiniSystem": keep them
  true if the design changes (`grep -rl MiniSystem ~/krpcLab ~/kspfarm/README.md ~/.claude/docs/ksp.md`).
- This mod changes the game itself. It is not an autopilot, so the "cheaty" rule doesn't apply.
