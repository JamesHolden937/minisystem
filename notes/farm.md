# Test copies of the game (skill `kspfarm`)

## Instances (recipes in `tools/farm/`)
- **kscale1** (kRPC 50220): the live game with this repo's MiniSystem linked in. Use it for anything visual. Refused for graphics memory: `kspfarm set kscale1 --res 1152x648 --setting TEXTURE_QUALITY=1`,
  and back to `--res 1600x900 --setting TEXTURE_QUALITY=0` afterwards.
- **mini0** (50200): small and fast, for dumps and `verify.py`.
- `live0` is an old copy at TPR `Scale = Stock`, and `kscale0` a 2x Kerbin test: neither matches the live game.

## Traps
- **`~/KSP-RT` when the farm refuses** (2027-01-01: after Retooled alpha.13 kscale1 wants 14 to 16.5 GB of GPU memory and is refused; no measured profile). It runs outside kspfarm at the live settings (4K, DLSS, 8.7 GB), save `LightLab`, 4K window on the desktop (user's OK for these tests). Its `MiniSystemWeather.cfg` is old (Dec 27): swap in the repo's and put it back. Load a save only after EVE is ready, or no clouds.
- **Several agents, one game:** a `mkdir` lock in the scratchpad worked; it has no queue order, and holders must be told to release between runs.
- **`kspfarm start` runs `farmSync.sh`, which updates the user's live Retooled.** With `/tmp` full (2026-12-31) the update failed and left the live game at stock 1.12.5 and the farm copied from it. Start test games with `KSP_NO_UPDATE=1`.
  Repair: `retooled-patch apply` with the patch in `~/.local/share/ksp-retooled/` and `TMPDIR` on disk, then `KSP_NO_UPDATE=1 farmSync.sh`.
- `kspfarm start` first syncs with the live game and may **rebuild** instances: only what the recipe holds survives (old folder once in `~/kspfarm/.prev/`).
- Wait for `[EVE CloudsManager]: Loading body Kerbin` in `KSP.log` before loading a save, or the game shows no clouds. `kspfarm wait` never
  reports ready on kscale1: poll `kspfarm do kscale1 status`.
- Never link a live-game folder into an instance: Scatterer writes its settings and cache through the link (copy the folder instead).
- For before/after shots, pause the game (kRPC `krpc.paused`) and shoot off / on / off: moving cloud shadows change the ground more than most fixes do.
- **kscale1 needs 13.3 GB of GPU memory + 1 GB reserve**, about what is free with the desktop running. Close other GPU programs, or pass a copy of
  `~/.config/kspfarm/config.json` with `reserve_vram_gb` 0 as `KSPFARM_CONFIG`.
- `kspfarm start` blocks until a save is loaded: load one with `kspfarm do` once the menu is up, or the start fails after 1 h. kRPC answers only then.
- Stock-scale run on kscale1: replace the MiniSystem link by a folder holding a dummy non-cfg file, or `kspfarm` finds no measured profile and refuses.
- kscale1's recipe links MiniSystem and adds `test/saves` (dry-run only, no rebuild yet). Its extra saves (`c_orb*`, `g*`, `lc*`, and `c0_*`, `g0*`, `lc0_*` at
  stock size) and raw Parallax bakes exist only in the instance.
- farmSync fails to rebuild trainer0/viz0 (another project's recipe: `GameData/ContractPacks/GAP` missing).
