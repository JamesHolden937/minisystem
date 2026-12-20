"""Relief of every body with the active vessel parked in its SOI (surface_height is wrong for a body whose maps are not loaded): loads test/saves k_orb_<Body>, checks
the vessel's body, runs the bodyRelief scan.  Usage: scanAll.py PORT STEP OUTFILE [Body ...]  (instance must be running, saves copied to its saves/default)"""
import sys, subprocess, krpc, os
port, step, out = sys.argv[1], sys.argv[2], sys.argv[3]
names = sys.argv[4:] or ['Moho','Eve','Gilly','Kerbin','Mun','Minmus','Duna','Ike','Dres','Laythe','Vall','Tylo','Bop','Pol','Eeloo']
here = os.path.dirname(__file__); f = open(out, 'w')
for n in names:
    subprocess.run(['kspfarm', 'do', sys.argv[5] if False else os.environ.get('INST', 'kscale1'), 'load', f'default/k_orb_{n}', 'scene=flight'], capture_output=True)
    c = krpc.connect(name='scan', address='127.0.0.1', port=int(port)); b = c.space_center.active_vessel.orbit.body.name; c.close()
    if b != n: line = f'{n}: vessel is at {b}, skipped'
    else: line = [l for l in subprocess.run([sys.executable, os.path.join(here, 'bodyRelief.py'), port, step, n], capture_output=True, text=True).stdout.split('\n') if l.startswith(n)][0]
    print(line, flush=True); f.write(line + '\n'); f.flush()
