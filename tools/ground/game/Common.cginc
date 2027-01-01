// Ground of the game, shared by Ground.shader, Grass.shader and Tiles.compute. From ../Ground.cginc (the test scene), pictures only, and exact anywhere on the planet:
// all coordinates are metres from the camera in a level frame (x east, y up, z north, fixed to the ground), and the plugin says for every pattern where the camera stands in it: whole cells + rest, worked out in doubles.
#ifndef MINI_GROUND
#define MINI_GROUND
float4 _GrX, _GrY, _GrZ, _GrEye, _GrUp;          // the frame's axes in the world; camera, pixels a m at 1 m; up at the camera, camera's height over the sea
float4 _GrI[14], _GrF[14], _GrH[15], _GrFlat[16], _GrCraft; float _GrR, _GrFlats;          // patterns: whole cells, rest; hexagons: whole xy, rest zw; ground kept flat under craft: middle, radius; all of them together; the planet's radius
float3 Rel(float3 world) { float3 d = world - _GrEye.xyz; return float3(dot(_GrX.xyz, d), dot(_GrY.xyz, d), dot(_GrZ.xyz, d)); }
float3 Turn(float3 v) { return float3(dot(_GrX.xyz, v), dot(_GrY.xyz, v), dot(_GrZ.xyz, v)); }
float3 Back(float3 v) { return _GrX.xyz * v.x + _GrY.xyz * v.y + _GrZ.xyz * v.z; }
float3 UpAt(float3 world) { return normalize(_GrUp.xyz + (world - _GrEye.xyz) / _GrR); }
float Alt(float3 world) { float3 d = world - _GrEye.xyz; float u = dot(_GrUp.xyz, d); return _GrUp.w + u + (dot(d, d) - u * u) / (2 * _GrR); }
uint H1(uint3 q) { uint h = q.x * 1597334673u ^ q.y * 3812015801u ^ q.z * 2798796415u; h ^= h >> 15; h *= 2246822519u; h ^= h >> 13; h *= 3266489917u; return h ^ (h >> 16); }
float4 R4(uint h) { return float4(h & 255u, h >> 8 & 255u, h >> 16 & 255u, h >> 24) / 255.; }
float3 Dir(int3 q) { return R4(H1(asuint(q))).xyz * 2 - 1; }
#define FADE(size) saturate(2 - 4 * w / (size))
// gradient noise, about -1..1. k: which pattern
float N3(float3 p, float3 size, int k)
{
    float3 x = p / size + _GrF[k].xyz; int3 i = (int3)floor(x); float3 f = x - i, u = f * f * f * (f * (f * 6 - 15) + 10); i += (int3)_GrI[k].xyz;
    float A = dot(Dir(i), f), B = dot(Dir(i + int3(1,0,0)), f - float3(1,0,0)), C = dot(Dir(i + int3(0,1,0)), f - float3(0,1,0)), E = dot(Dir(i + int3(1,1,0)), f - float3(1,1,0)), K = dot(Dir(i + int3(0,0,1)), f - float3(0,0,1)), L = dot(Dir(i + int3(1,0,1)), f - float3(1,0,1)), M = dot(Dir(i + int3(0,1,1)), f - float3(0,1,1)), N = dot(Dir(i + 1), f - 1);
    return lerp(lerp(lerp(A, B, u.x), lerp(C, E, u.x), u.y), lerp(lerp(K, L, u.x), lerp(M, N, u.x), u.y), u.z) * 1.4;
}
float N2(float3 p, float size, int k)
{
    float2 x = p.xz / size + _GrF[k].xz; int2 i = (int2)floor(x); float2 f = x - i, u = f * f * f * (f * (f * 6 - 15) + 10); i += (int2)_GrI[k].xz;
    return lerp(lerp(dot(Dir(int3(i, k)).xy, f), dot(Dir(int3(i + int2(1,0), k)).xy, f - float2(1,0)), u.x), lerp(dot(Dir(int3(i + int2(0,1), k)).xy, f - float2(0,1)), dot(Dir(int3(i + 1, k)).xy, f - 1), u.x), u.y) * 1.5;
}
// patches 4 to 200 m wide. x: lush or dry, y: bare or thick, z: rock, warm or cold
float3 Patches(float3 p, float w)
{
    float a = N2(p, 170, 0), b = N2(p, 47, 1), c = N2(p, 13, 2), d = N2(p, 4.1, 3) * FADE(4.1);
    return float3(.55 * a + .35 * b + .25 * c + .15 * d, .3 * b + .5 * c + .45 * d, .7 * a - .5 * b + .3 * c);
}
float Flat(float3 world)          // 0 under craft and round them, where the ground must lie as the game's own (feet and wheels stand on that)
{
    float f = 1; if (_GrFlats < .5 || distance(world, _GrCraft.xyz) > _GrCraft.w) return 1;
    for (int k = 0; k < (int)_GrFlats; k++) f = min(f, smoothstep(0, 3, distance(world, _GrFlat[k].xyz) - _GrFlat[k].w)); return f;
}
// how rocky by slope alone: below 0 turf, above rock; the border wanders by some 15 deg of slope, in patches of 4 to 200 m
float Rocky(float steep, float3 b) { return (.895 - steep) / .055 + 2.1 * b.y + 1.5 * b.z; }
// What kind of ground: not kinds of material but settings of one, which run into each other over kilometres (params.png, ../lines.py). x dry, y wet, z cold, w red badlands
Texture2D _GrParams; SamplerState sampler_GrParams; float4 _GrMap, _GrMapD;          // place on the planet's maps: the camera's, and a metre east and north
float4 Kinds(float3 p, float3 b)
{
    float4 k = _GrParams.SampleLevel(sampler_GrParams, _GrMap.xy + p.x * _GrMapD.xy + p.z * _GrMapD.zw, 0); k.x = saturate(k.x + 2 * k.x * (1 - k.x) * b.x);          // patches where the two meet
    return float4(smoothstep(.04, .6, k.x), smoothstep(.45, .9, k.y) * (1 - smoothstep(.04, .3, k.x)), smoothstep(.1, .8, k.z), smoothstep(.1, .7, k.w));
}
// Upland moor (asked 2027-01-01: highlands like Scotland): from 350 to 800 m up, where neither dry, cold nor badlands
float Moor(float alt, float4 kind) { return smoothstep(350, 800, alt) * (1 - kind.x) * (1 - kind.z) * (1 - kind.w); }
// crags that break through the turf on the moor, some 20 to 150 m, sooner on shoulders and slopes. On the scale of Rocky: over 0 rock
float Crag(float3 p, float w, float steep, float moor, float3 b)
{
    if (moor <= 0) return -9;
    float n = .6 * N2(p, 170, 0) + .75 * N3(p, float3(70, 40, 70), 4) + .35 * N3(p, float3(13, 7, 13), 6) * FADE(13) + .15 * b.y;
    return lerp(-9, (n + 4 * min(1 - steep, .12) - .50) * 9, saturate(4 * moor));
}
// the moor's colours, each in broad soft patches with ragged edges: straw and olive grass, heather, rust bracken, dark peat. x: heather, y: rust, z: peat. Patterns other than the crags' own, or every crag gets a ring
float3 MoorPatches(float3 p, float w, float3 b)
{
    float a = N2(p, 170, 0), far = N2(p, 800, 10), wide = N2(p, 2600, 9), m = N2(p, 47, 1), ragged = .22 * N2(p, 13, 2) * FADE(13) + .16 * N2(p, 4.1, 3) * FADE(4.1);
    float heather = smoothstep(-.20, .45, .35 * m - .35 * a + .7 * far + ragged), rust = smoothstep(.10, .55, .55 * a + .35 * m - .45 * far + .4 * wide + ragged) * (1 - heather), peat = smoothstep(.25, .65, -.6 * a - .5 * m - .3 * wide + ragged);
    return float3(heather, rust, peat);
}
float3 MoorTint(float3 c, float3 m, float3 b, float moor)
{
    float l = dot(c, float3(.3, .6, .1));
    float3 t = l * lerp(float3(1.20, 1.06, .68), float3(.98, 1.07, .70), saturate(.5 + b.x));          // straw, olive
    t = lerp(t, l * float3(1.04, .76, .70), .9 * m.x); t = lerp(t, l * float3(1.28, .93, .58), .65 * m.y); t = lerp(t, l * float3(.76, .68, .58), .6 * m.z);
    return lerp(c, t, moor);
}
struct Tile { float3 p; float h; float3 n; float turn; float3 c; float seed; };
#endif
