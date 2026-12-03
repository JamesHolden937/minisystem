# minisystem

A KSP 1.12 Kopernicus / ModuleManager patch that shrinks the stock Kerbol system, plus the tools that design and check it.

**Delta-v map:** an interactive page that computes low-orbit to low-orbit delta-v and travel time between every planet and moon of the patched system, with bi-elliptic transfers (apoapsis slider) and a live porkchop plot. It lives in [`docs/`](docs) and is served by GitHub Pages.

- `tools/config.py` holds every design factor; `tools/genPatch.py` writes `GameData/MiniSystem/MiniSystem.cfg` from it.
- `tools/exportSim.py` writes `docs/bodies.json`, the patched orbital elements the page uses.
- `docs/engine.js` is the transfer engine (Kepler ephemeris, Lambert solver, patched-conic costs). `sim/precompute.mjs` runs it over all pairs and writes `docs/legs.json`.

```
python3 tools/exportSim.py     # docs/bodies.json
node sim/precompute.mjs        # docs/legs.json (a few minutes)
python3 -m http.server -d docs # open http://localhost:8000
```

See `CLAUDE.md` and `HANDOFF.md` for the design notes.
