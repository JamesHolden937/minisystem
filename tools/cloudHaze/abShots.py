#!/usr/bin/env python3
"""Off / on / off screenshots of kscale1 with the game paused, for tuning MiniSystemCloudHaze (needs a TUNE=1 build, see build.sh).
Usage: ~/krpcLab/.venv/bin/python abShots.py SAVE|- TAG "strength=0.8 grey=0.9 nearPath=2000" heading:pitch[:dist][,...]
Writes logs/shots/TAG_<view>_{off,on,off2}.png; off2 - off is the noise. Prints the Sun's elevation and the plugin's own state."""
import krpc,sys,time,subprocess,os
from math import *
save,tag,on,views=sys.argv[1:5]
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','logs','shots'); OUT=os.path.realpath(OUT); os.makedirs(OUT,exist_ok=True)
def do(*a): return subprocess.run(['kspfarm','do','kscale1',*a],check=True,capture_output=True,text=True).stdout.strip()
if save!='-': do('load','default/'+save,'scene=flight')
c=krpc.connect(name='aba',port=50220); sc=c.space_center; cam=sc.camera
v=sc.active_vessel; p=sc.bodies['Sun'].position(v.surface_reference_frame); n=sqrt(sum(x*x for x in p))
print(tag,'UT %.0f sun az %.0f el %.1f alt %.0f'%(sc.ut,degrees(atan2(p[2],p[1]))%360,degrees(asin(p[0]/n)),v.flight().mean_altitude))
time.sleep(3); cam.mode=type(cam.mode).free
for i,a in enumerate(views.split(',')):
    q=[float(x) for x in a.split(':')]
    c.krpc.paused=False; cam.heading,cam.pitch=q[0],q[1]; cam.distance=q[2] if len(q)>2 else 30
    time.sleep(1.5); c.krpc.paused=True
    for name,par in(('off',['strength=0']),('on',on.split()),('off2',['strength=0'])):
        r=do('call','CloudHaze.set',*par); time.sleep(1.5)
        do('screenshot',os.path.join(OUT,'%s_%d_%s.png'%(tag,i,name)))
    c.krpc.paused=False
    print(' view',a,r.split('|')[-1])
