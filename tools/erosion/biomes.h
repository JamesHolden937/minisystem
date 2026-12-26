// One recipe per Kerbin biome, on top of a smooth base (what a 580 m/px height map can hold). Sizes in metres.
#pragma once
#include "erosionNoise.h"
namespace ero {
enum Biome { Grasslands, Highlands, Mountains, Deserts, Badlands, Tundra, IceCaps, IceShelf, Shores, ColdShores, Seabed, NBIOME };
static const char* NAMES[] = {"Grasslands", "Highlands", "Mountains", "Deserts", "Badlands", "Tundra", "IceCaps", "IceShelf", "Shores", "ColdShores", "Seabed"};

// H = height and slope of the map at p, n = up. Returns the finished height.
template<class P = D3> ERO_FN H4 biome(Biome b, P p, V3 n, H4 H) {
    switch (b) {
    case Grasslands: {   // rain and creeping soil: rounded hills, sparse V-shaped stream valleys
        H = flat(add(H, noise(p, 2600, 11), 22), n);
        return gullies(p, n, H, {1500, 4, 0.85f, 0.8f, 0.15f, 0.18f, 0.4f, 0.5f}, 12);
    }
    case Highlands: {    // wet old mountains: long rounded spurs, deep glens
        H = flat(add(H, noise(p, 3000, 21), 30), n);
        return gullies(p, n, H, {1500, 4, 0.75f, 0.75f, 0.35f, 0.14f, 0.6f, 0.5f}, 22);
    }
    case Mountains: {    // frost and ice: knife ridges, steep chutes, filled valley floors
        H = flat(add(H, noise(p, 3200, 31), 60), n);
        return gullies(p, n, H, {1700, 5, 0.8f, 0.8f, 0.8f, 0.06f, 0.9f, 0.5f}, 32);
    }
    case Deserts: {      // wind: dune seas in the lows, wadi-cut rock where it is steep or high
        float sand = noise(p, 14000, 41).h + 0.25f * noise(p, 3500, 42).h, slope = len(H.g);
        float dune = smooth(-0.15f, 0.25f, sand) * (1 - smooth(0.05f, 0.12f, slope));
        H4 R = gullies(p, n, H, {1500, 4, 0.8f, 0.8f, 0.6f, 0.08f, 0.5f, 0.4f}, 43, 1 - dune);
        V3 wind = unit(heading(n, 75 + 25 * noise(p, 9000, 44).h));
        R = waves(p, R, wind, 1300, 95 * dune, 0.27f, 45);
        return waves(p, R, unit(wind + cross(n, wind) * 0.45f), 330, 13 * dune, 0.3f, 46);
    }
    case Badlands: {     // cloudbursts on bare soft rock in beds: benches, cliffs, dense gullies
        float slope = len(H.g);
        H = flat(add(H, noise(p, 3000, 51), 40), n);
        H = gullies(p, n, H, {1500, 4, 0.9f, 0.85f, 0.5f, 0.08f, 0.7f, 0.3f}, 52);
        return strata(H, 110, 14 * noise(p, 6000, 53).h, 0.8f * smooth(0.02f, 0.1f, slope));
    }
    case Tundra: {       // old ice sheet: drumlins along the ice flow, kettle lakes, faint streams
        H = gullies(p, n, H, {1500, 3, 0.7f, 0.75f, 0.1f, 0.2f, 0.3f, 0.5f}, 66);
        V3 ice = unit(heading(n, 160 + 30 * noise(p, 16000, 61).h));
        float d = std::max(0.f, noise(p, 1900, 62).h - 0.3f), field = smooth(-0.4f, 0.3f, noise(p, 7000, 63).h);
        Phase f = stripes(p, 620, cross(n, ice), 64);
        H.h += field * 32 * (0.5f + 0.5f * f.c) * clamp01(0.55f + 0.9f * noise(p, 1700, 65).h) - 90 * d * d;
        return H;
    }
    case IceCaps: {      // wind-packed snow over ice: smooth domes, sastrugi, crevasses where the ice steepens
        float cr = smooth(0.05f, 0.1f, len(H.g));
        Phase f = stripes(p, 260, H.g * (1 / (len(H.g) + 1e-6f)), 74);     // across the slope, unlike gullies
        H = flat(add(H, noise(p, 2600, 71), 14), n);
        H = waves(p, H, unit(heading(n, 30 + 30 * noise(p, 12000, 72).h)), 420, 5, 0.35f, 73);
        H.h -= cr * 26 * smooth(0.55f, 0.95f, f.c) * f.m;
        return H;
    }
    case IceShelf: {     // floating ice: flat, long rifts, pressure ridges
        Phase f = stripes(p, 5200, unit(heading(n, 20 + 60 * noise(p, 15000, 81).h)), 82);
        Phase r = stripes(p, 1500, unit(heading(n, 95 + 60 * noise(p, 9000, 83).h)), 84);
        float where = smooth(-0.1f, 0.35f, noise(p, 9000, 85).h), rough = noise(p, 500, 86).h;
        H.h += 2.5f * rough - 34 * where * smooth(0.5f, 0.75f, f.m) * smooth(0.965f, 0.99f, f.c / f.m + 0.012f * rough)
             + 9 * (1 - where) * r.m * smooth(0.9f, 1.f, r.c / r.m) * (1 + rough);
        return H;
    }
    case Shores: {       // sea level = 0: beach ridges along the shore, low hills with short gullies behind
        float inland = smooth(5, 50, H.h);
        H = flat(add(H, noise(p, 2200, 91), 3 + 14 * inland), n);
        H = gullies(p, n, H, {1100, 4, 0.7f, 0.75f, 0.3f, 0.15f, 0.4f, 0.4f}, 92, inland);
        float s, c; sincosTurn(H.h * (1.f / 3.2f), s, c);
        H.h += 1.3f * c * smooth(-0.3f, 0.5f, noise(p, 2500, 93).h) * smooth(0.f, 2.f, H.h) * (1 - smooth(8, 25, H.h));
        return H;
    }
    case ColdShores: {   // ice-cut coast: drowned valleys, bare rounded rock, skerries
        H = flat(add(H, noise(p, 2600, 101), 45), n);
        return gullies(p, n, H, {1500, 4, 0.7f, 0.75f, 0.75f, 0.12f, 0.7f, 0.4f}, 102);
    }
    case Seabed: {       // turbidity currents: canyons down the slopes, abyssal hills on the plains
        float slope = len(H.g);
        H = gullies(p, n, H, {2000, 3, 0.7f, 0.7f, 0.25f, 0.2f, 0.4f, 0.5f}, 111);
        Phase f = stripes(p, 2400, unit(heading(n, 80 + 40 * noise(p, 30000, 112).h)), 113);
        H.h += 45 * (1 - smooth(0.02f, 0.05f, slope)) * f.c * f.m * f.m;
        return H;
    }
    default: return H;
    }
}
}
