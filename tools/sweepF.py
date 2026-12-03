"""Sweep F (= G) downward and report what binds first.  Usage: sweepF.py [F ...]
Only rows whose slack changes with F are ranked (the fixed design choices, like Minmus's SOI, always sit where they are)."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import check
fs = [float(x) for x in sys.argv[1:]] or [0.2, 0.15, 0.1, 0.07, 0.05, 0.04, 0.03, 0.025, 0.02]
FIXED = set()
ref = {(g, l): s for g, l, v, lim, s in check.run(0.2)}
for F in fs:
    rows = [r for r in check.run(F) if r[1] not in FIXED and abs(r[4] / ref.get((r[0], r[1]), 1e9) - 1) > 1e-6]
    rows.sort(key=lambda r: r[4])
    if not rows: print(f'F={F}: (reference)'); continue
    year = 1840709 * F / 0.2 / 21600 / check.C.SUN_BOOST**0.5
    print(f"F={F:<5} Kerbin year {year:5.1f} d | tightest: " +
          '; '.join(f"{l} x{s:.2f}" for g, l, v, lim, s in rows[:4]) + ('   <-- FAIL' if rows[0][4] < 1 else ''))
