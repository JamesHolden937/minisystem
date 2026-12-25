#!/usr/bin/env python3
"""Stock's rivers (long narrow water at sea level) against those planet.py computes: how many lie close, and a map, logs/procKerbin/rivers.png (orange, red: stock; blue: ours, dark over 15 km3 a year).
  .venv/bin/python tools/kerbin/riverCheck.py"""
import sys; sys.path.insert(0,"tools/kerbin")
import numpy as np, cupy as cp, planet as P, region as K
from cupyx.scipy.ndimage import distance_transform_edt as edt, label
from PIL import Image
b=np.load("logs/stockMaps/Kerbin/biomes.npz"); n=[str(s) for s in b["names"]]
h=K.turned(np.load("logs/stockMaps/Kerbin/map.npz")["height"]).reshape(2048,2,4096,2).mean((1,3))
wat=cp.asarray(b["index"]==n.index("Water")); low=cp.asarray(h<=0)
la=np.radians(90-(np.arange(2048)+.5)/2048*180); cos=cp.asarray(np.cos(la),cp.float32)[:,None]; px=np.pi*1500/2048
for name,W in (("water biome",wat),("height at or below the sea",low)):
    # narrow water: not reached by a circle of 10 km that fits in the water (grid distances, latitudes under 65 only)
    core=edt(W)*px>10; near=edt(~core)*px<13
    thin=W&~near; thin[cp.abs(cp.asarray(np.degrees(la)))>65]=False
    k,m=label(thin,cp.ones((3,3))); kk=cp.asnumpy(k); area=np.bincount(kk.ravel(),np.broadcast_to(cp.asnumpy(cos)*px*px,kk.shape).ravel())
    out=[]
    for i in np.argsort(-area[1:])[:400]+1:
        if area[i]<60: break
        y,x=np.nonzero(kk==i); c=np.cos(la[y].mean()); L=np.hypot((y.max()-y.min())*px,(x.max()-x.min())*px*c)
        if L>60 and area[i]/L<14: out.append((L,area[i]/L,np.degrees(la[y].mean()),(x.mean()+.5)/4096*360-180,i))
    out.sort(reverse=True); print(name,": long narrow waters",len(out)); print("  "+"  ".join(f"{L:.0f} km x {w:.0f} at {a:.0f},{o:.0f}" for L,w,a,o,_ in out[:14]))
    if name=="water biome": S=np.isin(kk,[o[4] for o in out]); T=out
    else: S2=np.isin(kk,[o[4] for o in out]); T2=out
z=np.load("logs/procKerbin/planet.npz"); r=z["river"]; sea=z["sea"]
R=np.repeat(np.repeat(r*(~sea),2,0),2,1)
for name,S_,T_ in (("water biome",S,T),("height",S2,T2)):
    if not S_.any(): continue
    for thr in (4e3,15e3):
        d=cp.asnumpy(edt(cp.asarray(~(R>thr)))*px); rnd=~cp.asnumpy(wat)&(np.abs(np.degrees(la))[:,None]<65)
        print(name,"stock river pixels within 15 km of one of my rivers over",int(thr/1e3),"km3/yr:",f"{(d[S_]<15).mean():.0%}, any land pixel {(d[rnd]<15).mean():.0%}")
L=np.repeat(np.repeat(~sea,2,0),2,1); im=np.where(L[...,None],[.80,.82,.74],[.55,.66,.78]); 
grow=lambda m,k:cp.asnumpy(edt(cp.asarray(~m))<k)
im[grow((R>15e3),2.6)]=[.10,.35,.80]; im[grow((R>4e3)&(R<=15e3),1.4)]=[.35,.55,.90]
im[grow(S2,2.6)]=[.95,.55,.10]; im[grow(S,2.6)]=[.85,.10,.10]
Image.fromarray((im*255).astype("uint8")).resize((2048,1024),Image.LANCZOS).save("logs/procKerbin/rivers.png")
rr=r[sea]; print("my rivers reaching the sea: over 15 km3/yr",int((rr>15e3).sum()),"sea cells; biggest",[int(v/1e3) for v in np.sort(rr)[::-1][:5]],"km3/yr")
