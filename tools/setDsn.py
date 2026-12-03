"""Set CommNet's DSNModifier (ground-station range) in a KSP save to F, after backing the file up.
The DSN levels are 2/50/250 Gm; interplanetary distances shrink by F, so the stations should too.  The antenna side is
GameData/MiniSystem/MiniSystemComms.cfg.  Usage: setDsn.py SAVE_DIR [value]   (default value = config F; 1 undoes it)
Close the game first; the file is rewritten in place and kept as persistent.sfs.bak-dsn."""
import os, re, shutil, sys
sys.path.insert(0, os.path.dirname(__file__))
from config import F
save = sys.argv[1]; value = float(sys.argv[2]) if len(sys.argv) > 2 else F
import glob
files = [os.path.join(save, 'persistent.sfs')] + sorted(glob.glob(os.path.join(save, 'FMRS_main_save.sfs')) + glob.glob(os.path.join(save, 'FMRS', '*.sfs')))
done = 0
for p in files:       # persistent.sfs, and FMRS's revert points (a revert would otherwise bring the old value back)
    if not os.path.exists(p): continue
    txt = open(p).read()
    new, n = re.subn(r'(CommNetParams\s*\{[^}]*?DSNModifier\s*=\s*)[0-9.eE+-]+', lambda m: m.group(1) + f"{value:g}", txt, count=1)
    if n != 1 or new == txt: continue
    shutil.copy(p, p + '.bak-dsn'); open(p, 'w').write(new); done += 1; print(f"{p}: DSNModifier = {value:g}")
if not done: sys.exit("nothing changed in " + save)
