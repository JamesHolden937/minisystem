"""Writes ~/KSP-Retooled/GameData/KerbinScale2Test/KerbinScale2Test.cfg: the MiniSystem Sun + Kerbin orbit/day blocks (from DisabledMods/MiniSystem or GameData/MiniSystem)
plus the 2x Kerbin patch from tools/kerbinScale2.py (args passed through).  Temporary test install; the game must be closed.  Usage: installKerbinScale2Test.py [FREQ [AMP [DETAIL [DFREQ]]]]"""
import re, os, sys, subprocess
H = os.path.expanduser('~/KSP-Retooled'); here = os.path.dirname(os.path.abspath(__file__))
subprocess.check_call([sys.executable, os.path.join(here, 'kerbinScale2.py')] + sys.argv[1:], stdout=subprocess.DEVNULL)
mini = next(p for p in (H + '/GameData/MiniSystem/MiniSystem.cfg', H + '/DisabledMods/MiniSystem/MiniSystem.cfg') if os.path.exists(p))
src = open(mini).read(); tpr = src[src.index('@Kopernicus:LAST[MiniSystem]:NEEDS[TPR]'):]
blk = lambda n: re.search(rf'\n    @Body\[{n}\]\n    \{{\n.*?\n    \}}\n', tpr, re.S).group(0)
k2 = open(os.path.join(here, '..', 'test', 'KerbinScale2', 'GameData', 'KerbinScale2', 'KerbinScale2.cfg')).read()
hdr = k2.split('\n', 1)[0]
out = ('// TEMPORARY test install: the MiniSystem Sun and Kerbin orbit/day plus Kerbin at 2x radius. No other planet is changed.\n' + hdr + '\n'
       '// Uninstall: delete this folder, move DisabledMods/MiniSystem back to GameData/MiniSystem.\n'
       '@Kopernicus:LAST[KerbinScale2Test]:NEEDS[TPR]\n{' + blk('Sun') + blk('Kerbin') + '}\n\n' + k2[k2.index('@Kopernicus'):].replace('LAST[KerbinScale2]', 'LAST[KerbinScale2Test]'))
d = H + '/GameData/KerbinScale2Test'; os.makedirs(d, exist_ok=True); open(d + '/KerbinScale2Test.cfg', 'w').write(out); print(d, hdr)
