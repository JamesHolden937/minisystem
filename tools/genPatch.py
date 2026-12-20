"""Write GameData/MiniSystem/MiniSystem.cfg from tools/config.py and the measured pre-patch bodies:
  data/bodies.json       stock system (farm without TPR)        -> block :NEEDS[!TPR]
  data/live/bodies.json  the live game's system (TPR installed)  -> block :NEEDS[TPR]
TPR (The Planet Revamp?) deletes the stock bodies and re-adds them in its FOR[Q_TPR] pass, so the patch
runs in LAST[MiniSystem], after every FOR pass, and writes absolute values measured from that setup.
Goal (user): everything close to stock except time.
  - planets' SMA x F, Kerbol GM x G (= F x SUN_BOOST: heliocentric speeds x sqrt(SUN_BOOST)), Kerbol radius x
    SUN_RADIUS (= F: the Sun's apparent size from every planet stock), sunAU x F (lens flare stock).
  - moons (bodies orbiting a planet) SMA x H; tidally locked ones stay locked.  Moons of moons untouched.
  - Kerbin's solar day kept at its measured value: sidereal rotation set explicitly with
    solarRotationPeriod = false (stock stores a solar day, TPR a sidereal period; this works for both)."""
import json, os, sys
from math import pi, sqrt
sys.path.insert(0, os.path.dirname(__file__))
import config as C
from config import F, G, H, SUN_RADIUS
import layout
root = os.path.join(os.path.dirname(__file__), '..')

def block(B, needs, label):
    sun = B['Sun']; mu = sun['GM'] * G
    k = B['Kerbin']; solar = 1 / (1/k['rotation_period'] - 1/k['period'])     # measured solar day
    out = [f"// {label}", f"@Kopernicus:LAST[MiniSystem]:NEEDS[{needs}]", "{",
           "    @Body[Sun]", "    {", "        @Properties", "        {",
           "            !geeASL = delete", "            !mass = delete",
           f"            %radius = {sun['radius']*SUN_RADIUS:.1f}",
           f"            %gravParameter = {mu:.10e}", "        }",
           "        @ScaledVersion", "        {", "            %Light", "            {",
           f"                %sunAU = {k['sma']*F:.1f}", "            }", "        }", "    }"]
    M = layout.moons(B, F, G, H); N = layout.near(B, F, G)
    for b in sorted(B.values(), key=lambda b: (b['parent'] != 'Sun', b.get('sma', 0))):
        par = b['parent']
        if par is None: continue
        planet = par == 'Sun'
        if not planet and b['name'] not in M and b['name'] not in N:
            continue                                    # moon of a moon (TPR's hidden Magic Boulder)
        if planet:
            a, gm_par, extra = b['sma'] * F, mu, []
            o = layout.oriented(b, C.EELOO_MA if b['name'] == 'Eeloo' else None)
            if b['name'] == 'Eeloo' or o.get('retro'): extra = ["            !meanAnomalyAtEpoch = delete   // templates use either the radian or the degree key: keep one",
                                                                f"            %meanAnomalyAtEpochD = {o['mean_anomaly_epoch']*180/pi:.6f}"]
            if o.get('retro') or b['name'] in C.PLANET_TILT: extra += [f"            %inclination = {o['inc_deg']}", f"            %longitudeOfAscendingNode = {o['lan_deg']:.6f}",
                                         f"            %argumentOfPeriapsis = {o['argpe_deg']:.6f}"]
        elif b['name'] in N:             # near body: leaves its moon orbit for a heliocentric one beside its home planet
            m = N[b['name']]; a, gm_par = m['sma'], mu
            extra = ["            %referenceBody = Sun", f"            %eccentricity = {m['ecc']:.9f}", f"            %inclination = {m['inc']}",
                     f"            %longitudeOfAscendingNode = {m['lan']:.6f}", f"            %argumentOfPeriapsis = {m['argpe']:.6f}",
                     "            !meanAnomalyAtEpoch = delete", f"            %meanAnomalyAtEpochD = {m['ma']*180/pi:.6f}"]
        else:
            m = M[b['name']]; a, gm_par = m['sma'], B[m['parent']]['GM']; extra = []
            if m['parent'] != par: extra += [f"            %referenceBody = {m['parent']}"]
            if abs(m['ecc'] - b['ecc']) > 1e-9: extra += [f"            %eccentricity = {m['ecc']:.9f}"]
            if abs(m['inc'] - b['inc_deg']) > 1e-9: extra += [f"            %inclination = {m['inc']}"]
            if 'lan' in m: extra += [f"            %longitudeOfAscendingNode = {m['lan']:.6f}"]
            if 'argpe' in m: extra += [f"            %argumentOfPeriapsis = {m['argpe']:.6f}"]
            if 'ma' in m: extra += ["            !meanAnomalyAtEpoch = delete", f"            %meanAnomalyAtEpochD = {m['ma']*180/pi:.6f}"]
        period = 2*pi*sqrt(a**3 / gm_par)
        out += [f"    @Body[{b['name']}]", "    {", "        @Orbit", "        {",
                f"            %semiMajorAxis = {a:.1f}"] + extra + ["        }"]
        props = []
        if not planet and b['name'] not in N and abs(b['rotation_period'] - b['period']) < 1:
            if M[b['name']].get('retro'):     # tidallyLocked only spins prograde: spin backwards explicitly
                props += ["            %tidallyLocked = false", f"            %rotationPeriod = {-period:.6f}"]
            else:
                props += ["            %tidallyLocked = true", f"            %rotationPeriod = {period:.3f}"]
        if b['name'] == 'Kerbin':
            sid = 1 / (1/solar + 1/period)
            props += ["            %solarRotationPeriod = false",
                      f"            %rotationPeriod = {sid:.6f}   // sidereal; solar day {solar:.3f} s, year {period:.0f} s"]
        if props: out += ["        @Properties", "        {"] + props + ["        }"]
        out += ["    }"]
    return out + ["}", ""]

stock = json.load(open(os.path.join(root, 'data', 'bodies.json')))
live = json.load(open(os.path.join(root, 'data', 'live', 'bodies_quarter.json')))   # TPR Scale = Quarter (SIZE 2.5): radius, GM, SMA x2.5
out = ["// MiniSystem: generated by tools/genPatch.py -- do not edit by hand.",
       f"// planets' SMA x{F}, Kerbol GM x{G}, Kerbol radius x{SUN_RADIUS}, moons' SMA x{H} (Mun x{C.H_PARENT.get('Kerbin', H)}); Gilly and Minmus near bodies (Sun orbit at Eve's / Kerbin's SMA); Kerbin's solar day kept. Base: TPR at Scale = Quarter (x{C.SIZE}), so F, G, H are relative to the x{C.SIZE} bodies.", ""]
# no !TPR block: the 2.5x scale (SIZE) is TPR's "Quarter" preset, so only the TPR block is meaningful
out += block(live, "TPR", "TPR installed: values measured on a copy of the live game")
d = os.path.join(root, 'GameData', 'MiniSystem'); os.makedirs(d, exist_ok=True)
open(os.path.join(d, 'MiniSystem.cfg'), 'w').write('\n'.join(out))
print(f"wrote {len(out)} lines")

# --- CommNet: antenna ranges follow the distances they must span ---------------------------------------------
# Interplanetary distances shrink by F and moon distances by H, but planet sizes (and so low orbits) do not, so a
# single multiplier would break short-range links.  Stock antennaPower: 5 km (internal), 500 km (Communotron 16), 5 Mm
# (HG-5), 2-500 Gm (relays, dishes).  Tiers: < 1 Mm unchanged; 1 Mm-1 Gm x H (Kerbin-Mun now spans H x stock);
# >= 1 Gm x F (interplanetary).  The matching DSN change is the save's DSNModifier (tools/setDsn.py): ground
# stations are 2/50/250 Gm at levels 1-3, so x F too.  The mid tier runs first so a scaled value cannot fall into it.
comms = f"""// MiniSystem CommNet: generated by tools/genPatch.py -- do not edit by hand.
// antennaPower < 1 Mm unchanged; 1 Mm .. 1 Gm x{H}; >= 1 Gm x{F}.  DSN: set the save's DSNModifier to {F} (tools/setDsn.py).
@PART[*]:HAS[@MODULE[ModuleDataTransmitter]]:FINAL
{{
    @MODULE[ModuleDataTransmitter]:HAS[#antennaPower[>999999],#antennaPower[<1000000000]]
    {{
        @antennaPower *= {H}
    }}
    @MODULE[ModuleDataTransmitter]:HAS[#antennaPower[>999999999]]
    {{
        @antennaPower *= {F}
    }}
}}
// Serenity's deployable ground stations (ModuleGroundCommsPart, 10 Gm) are DSN-class: x F like the DSN.
@PART[*]:HAS[@MODULE[ModuleGroundCommsPart]]:FINAL
{{
    @MODULE[ModuleGroundCommsPart]:HAS[#antennaPower[>999999999]]
    {{
        @antennaPower *= {F}
    }}
}}
"""
open(os.path.join(d, 'MiniSystemComms.cfg'), 'w').write(comms)
print("wrote MiniSystemComms.cfg")

# --- Re-entry FX (stock and Firefly): plasma appears at speeds that scale with orbital velocity -----------------------
# Circular speed at a given g goes as sqrt(g R): x k = sqrt(SIZE) here.  Firefly has no speed input of its own: its strength is
# stock AerodynamicsFX's (decompiled 2026-12-20): state = InverseLerp(aeroFXStartThermalFX, aeroFXFullThermalFX, Mach) (white -> plasma) and
# FxScalar from 0.5 * (s1 rho^e1 + s2 rho^e2) * v^aeroFXVelocityExponent; Firefly's strength_base / particle_threshold only normalise that
# (scaling them made the effect stronger, not later).  So: Mach thresholds x k, density scalars x k^-exp, giving at speed k v what stock gives at v.
# ModuleManager turns the PHYSICSGLOBALS node into GameData/ModuleManager.Physics, which the game loads instead of Physics.cfg.
k = C.SIZE ** 0.5
kd = k ** -3.5   # aeroFXVelocityExponent is 3.5 in Physics.cfg
open(os.path.join(d, 'MiniSystemAeroFX.cfg'), 'w').write(f"""// generated by tools/genPatch.py: re-entry FX (stock and Firefly) at x sqrt(SIZE) = x{k:.4f} the speed (orbital velocity at the same surface gravity and {C.SIZE:g}x the radius)
@PHYSICSGLOBALS:FINAL
{{
    @aeroFXStartThermalFX *= {k:.4f}
    @aeroFXFullThermalFX *= {k:.4f}
    @aeroFXDensityScalar1 *= {kd:.5f}
    @aeroFXDensityScalar2 *= {kd:.5f}
}}
""")
print("wrote MiniSystemAeroFX.cfg")
