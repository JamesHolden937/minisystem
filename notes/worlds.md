# What each world should be

Ideas from 2026-12-23. **Nothing here is in the mod.** [U] = user's idea or decision, [P] = Claude's proposal, not judged unless noted.

**Read first:** the readable version, with open decisions, checks, every reference with its status, and draft report texts:
https://claude.ai/artifact/VUAgFUaShruce4mwNtiiRw (Claude doc "Minisystem world design", the user's; they may edit it).
Rules for every body: `procPlanets.md`. The Mun has its own file: `mun.md`.

## Principles
- [U] Too many stock bodies look like "gray rocks with holes on them"; every body should be interesting and worth visiting, keeping the stock vibe.
  Keep each world's vibe, change much else.
- [P] Exaggerate what players remember, invent where they remember nothing. Colour and brightness are the strongest cue. One sentence per world. Craters as the
  main feature only on Mun and Tylo.
- **Kerbin against Laythe and Eve [U, 2026-12-24]:** "The risk is that kerbin overrides places like laythe and eve. Vacuum rocks aren't much a worry. So we could make laythe really alien instead of making
  kerbin overly tame." So Kerbin may be as beautiful as it can, and the other two worlds with air win by being strange.
  [P] No shared signature: what Kerbin is known for (green, white beaches, turquoise shallows, river valleys, soft hills) does not appear on Laythe or Eve, and their signatures do not appear on Kerbin.
- Mysteries funny and deadpan, never creepy [U: creepy doesn't belong in KSP]. Game descriptions: `Squad/Localization/dictionary.cfg` 5165-5178.
- **Running joke [U]:** hints, "subtle but obvious", that the system was made for kerbals, and by someone (pokes fun at the principle of mediocrity).
  [P] deadpan science reports deny it; natural runway on Laythe, bench on Duna's summit, Mohole = globe's axle hole, blank patch on Eeloo. Dropped: an
  earlier civilisation.
- **Fiction references [U, rule]: one per franchise.** Hitchhiker's Guide = one tiny stretch of fjords on Kerbin's equator, where they can't form; the rest of
  Kerbin must make sense. The Expanse = Eve's Eros-shaped rock (so never tie the Dres wormhole to it).
- **Real-life references [U]:** no strict limit per world; mixed difficulty, so "almost nobody gets all of them, but there's something most people get".
  - Decided: tiny biome "Cornfield" on Kerbin (Cornfield Bomber, 1970; aircraft parts in the surface sample); Mars Climate Orbiter's unit mix-up on Duna;
    golf on the Mun (form open).
  - Rejected: Lowell's canals, Pluto's heart (too obvious), a 4.45x crater pair (too obscure), the "hole in one" crater on Duna (golf is the Mun's).
  - [P] must work as terrain or a plain joke if missed; at most one obvious per world; spread out. History is from memory: check before writing game text.
  - Biome size limit: one pixel of a 4096-wide map is 2.3 km on Kerbin.

## World by world
- **Kerbin** (started: `kerbin.md`) [U] a bit greener than Earth, must please others too. [P] keep the continents, KSC's coast, crater bay; better coasts and mountains.
- **Minmus** [P] a captured, evaporating comet (terraced shores, pits).
- **Moho** [U] the Mohole is what people remember; stock "just looks like a dirt ball". The live TPR map has only a dent about 40 km wide at the north pole.
  [P] shaft 5 km wide, 10 km deep; scorched metal, long scarps (shrinking squeezes: no open cracks), lava plains with columns, pale pits.
- **Eve** [U] alien paradise, hostile to kerbals; thick primordial sea ("Explodium Sea" in game); half-buried Eros-shaped rock as an Expanse nod; land may be
  biological if it is dead biomass; not disgusting. [P] fossil reefs, shell cliffs, terraced pools; rock 34 x 11 km on its side in Crater Lake; pale lilac
  stone, purple still dominant. Parallax places plants by altitude, slope, noise; per-biome control unchecked.
- **Gilly** [U] looks like a mini Bop and solid; should almost certainly not be solid. [P] rubble pile.
- **Duna** [U] "mars, but orange and drowning itself in sand", "could definitely use shield volcanoes". [P] dune seas, 3-4 shield volcanoes, one giant (12-15 km:
  **exception to the height rule not yet approved, ask**), layered caps, a bit redder. Ike does not hang still here: 36,632 s orbit against Duna's 100,559 s
  day, inclined 30 deg.
- **Ike** [U] ok, but unclear what it is meant to be. [P] shattered and re-assembled. TPR gives it an equatorial bulge (`VertexHeightOblate`, 5.6 km,
  pow 20): the same mod could make the Dres ridge; remove it from Ike then.
- **Dres** [U] (with Vall) "really need help"; equatorial ridge like Iapetus; halves may differ but not starkly; must still feel like Dres. [P] charcoal everywhere, pale
  marbled rock, bright-rimmed craters kept, giant south basin, smoother north.
  - [U] hidden wormhole that throws ships into an odd orbit, met by accident. [P] invisible 20 km zone over the equator, open about 2 % of the time, active ship
    only, no fast warp or burn, once per ship, survivable exits, off switch. Needs plugin code.
- **Laythe** [U] a freezing archipelago, "frigid, beautiful, and isolated", clearly alien landforms, but not as little land as 5 %; coastlines on all ocean worlds
  are "really dull". [P] ring islands (flooded calderas), giant tidal steps, stone towers, arcs; about 12 % land, clustered (current map 24 %, Kerbin 46 %).
  **Land layout [user asked 2026-12-24 whether changing it is safe; P: yes].** Stock (`logs/stockMaps/Laythe/layout.png`: land above, biomes below) has 5.8 % land, nearly all of it rings, broken rings, arcs and
  crescents of flooded craters, standing round one huge empty sea. That pattern is Laythe; single islands are not. Keep: Crescent Bay's island (about lat 35, lon 160), the broken ring with Crater Island in its middle (15, -65),
  the clean ring (35, 73; about 270 km wide), the empty DeGrasse Sea, all ten biome names. Redraw everything else as more rings and arcs up to the 12 %.
  So ring islands are Laythe's signature, and Kerbin's sample at 15, 119.7 should go (the note of the same day that gave them to Kerbin was wrong).
  Also only here: tidal steps, towers. Black rock and ice, no green, no pale beaches. Jool is 52 deg wide in
  its sky (15,000 km radius at 33,980 km), about 100 times our Moon's width, and stays on one side: use it as the light and the skyline.
- **Vall** [U] (with Dres) "really need help"; a mountainous snowball with cracks and shiny flat ice at their bottom. [P] tilted ice slabs along the cracks, plume snow,
  straight slide marks, no branching valleys. **Unanswered:** stock Eeloo already is a pale ball with brown cracks, so one of the two must change.
- **Tylo** see below.
- **Bop** [P] the Kraken's moon: coiled grooves, pit rows, playful. Dead Kraken's presence in the live game unchecked.
- **Pol** [U] ok, but unclear what it is meant to be. [P] pollen joke (game text: sharp everywhere, unexplained spires, jagged structures inside): spires are tips of
  crystals running through the moon; or dead, with frozen sulphur fountains as spikes and sulphur pools between.
- **Eeloo** see Vall; [P] blank patch.

## Tylo, squashed [U, numbers chosen by the user] -- passed a plain test in KSP, not in the mod
- 2 g at the poles, spin such that the ground leans at most 10 deg, mass below Eve's; 25 % wider than tall. Mid latitudes may be made inhospitable to
  landing, to encourage exploring on the ground.
- `tools/oblateTylo.py` solves it: equator 1500 km, poles 1200 km, GM 2.8243e13 (55 % of Eve, x1.60 today), day 6203.3 s, 1.12 g at the equator; steepest lean
  10.0 deg at latitude 40, always downhill towards the poles. Ideal landing: 2820 m/s at the equator with the spin (5860 against), 4850 at the poles.
- Shape: five stacked `VertexHeightOblate` (cos^2 .. cos^10) fit the ellipsoid to 1.4 m. This Kopernicus has no VertexHeightOblateAdvanced.
- **Tested** (oblate0, plain ball without terrain; `tools/farm/oblateTest.py`): felt gravity as designed at five latitudes; ground within 1 m; landed ships
  stay put, also through 800 s of x100-class warp (factor 4); an orbit 15 km above the equator ground is stable and warps. An upright probe holds on 7 and
  10 deg; a bare probe lying on its side crept downhill at 0.8 m/s at one of ten spots (lat 20, lon 30; repeatable; likely rolling, not confirmed).
- KSP counts altitude from the poles' level: the equator ground reads 300 km. Needed: `inverseRotThresholdAltitude`, PQS / ScaledVersion fades above 300 km
  (values in the script).
- `check.py` with the new mass: ALL OK; tightest Tylo-Vall x1.09 (was 1.27), SOI x1.21. The check knows nothing of the 300 km bulge.
- **Not tested:** legged landers, rovers, tall ships, real terrain on top, Parallax, the ground-to-orbit mesh switch up close, science altitude borders,
  polar low orbits.

## Stock reference pictures
`logs/stockTour/` (not in git): stock size, Parallax + Scatterer, no clouds, no TPR. Remake: `tools/farm/stock0.toml`, `stockTour.py`, `contactSheet.py`. stock0
uses under 4 GB of GPU memory at the space centre; kspfarm refused it until a run had measured it (user: "just run it").
