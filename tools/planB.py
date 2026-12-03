import sys, os, itertools; sys.argv=['x','1,1']; os.environ['MOID']='0'
sys.path.insert(0,'/home/holden/minisystem/tools')
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()): import minisystem as M
f=g=0.2
nat={p['name']:p['soi']*f*g**-0.4 for p in M.planets}
over={'Kerbin':60e6,'Eve':60e6,'Jool':400e6}
soi={**nat,**over}
for p in M.planets:
    reach=max([(m['apo']+m['soi']) for m in M.moons if m['parent']==p['name']] or [0])
    print(f"{p['name']:6} natural {nat[p['name']]/1e6:7.1f} Mm  used {soi[p['name']]/1e6:7.1f} Mm  moon reach {reach/1e6:6.1f} Mm  {'OK' if reach<soi[p['name']] else 'POKES OUT'}")
print("closest pairs: MOID / (SOI1+SOI2)")
r=[]
for p,q in itertools.combinations(M.planets,2):
    m=M.moid(p,q)*f; r.append((m/(soi[p['name']]+soi[q['name']]),p['name'],q['name'],m))
for x in sorted(r)[:4]: print(f"  {x[1]}-{x[2]} MOID {x[3]/1e6:.0f} Mm ratio {x[0]:.2f}")
