// The ground close up: meadow and rock from pictures made by ../make.cpp, laid out so that nothing repeats, large patches and the cliffs' beds by live noise, real bumps to 125 m. Drawn on Parallax's tiles (MiniSystemGround.cs).
// Sand, snow, desert, sea bed: only the map's colour with a little of the meadow's relief, until they have pictures of their own.
Shader "MiniSystem/Ground"
{
    Properties { _RockA("", 2D) = "grey" {} _RockB("", 2D) = "grey" {} _CliffA("", 2D) = "grey" {} _CliffB("", 2D) = "grey" {} _TurfA("", 2D) = "grey" {} _TurfB("", 2D) = "grey" {} _TurfM("", Vector) = (32,1,0,0) _TurfC("", Vector) = (.37,.38,.21,0) _MeadowA("", 2D) = "grey" {} _MeadowB("", 2D) = "grey" {} _Brown("", Float) = 1 _Tess("", Float) = 1 _Range("", Float) = 200 _Light("", Float) = 1.03 _Sky("", Float) = 0 _RockM("", Vector) = (4,1,0,0) _CliffM("", Vector) = (64,13,0,0) _CliffC("", Vector) = (.39,.37,.35,0) _Gully("", Float) = 1 _MeadowM("", Vector) = (2,.07,0,0) _RockC("", Vector) = (.4,.4,.4,0) _MeadowC("", Vector) = (.25,.2,.13,0) }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" }
        CGINCLUDE
        #pragma target 5.0
        #pragma only_renderers d3d11 glcore
        #ifdef UNITY_PASS_SHADOWCASTER
        #define SHADE 1
        #else
        #define SHADE 0
        #endif
        static float Least = 0;          // the finest detail, m, the bending of the mesh may see of the cliff's picture: steeper steps come out as saw teeth and draw the pictures out into hairs, so only their great forms are raised and the rest is drawn
        #include "UnityCG.cginc"
        #include "UnityPBSLighting.cginc"
        #include "Common.cginc"
        sampler2D _RockA, _RockB, _CliffA, _CliffB, _TurfA, _TurfB, _GrLines, _MeadowA, _MeadowB; float4 _RockM, _CliffM, _MeadowM, _TurfM; static float BedsK = .45;          // how strongly the rock's beds are coloured
        float3 _RockC, _CliffC, _MeadowC; float _Sky, _Brown, _Tess, _Range, _Light, _Gully, _GrTess;          // M: width, height; C: mean colour
        float Far(float d) { return saturate(1.25 - d / 100); }          // bumps: whole to 25 m, none from 125 m
        // the snow line wanders, in 900 m: tongues and bays 2.6 km and 800 m wide, lower on slopes facing the pole (out of the sun), higher on those facing the equator; weaker near the equator
        float _GrOld;          // test only (Ground.set old=1): the snow line as before
        float Wander(float3 p, float3 n) { return .55 * N2(p, 2600, 9) + .25 * N2(p, 800, 10) + .30 * n.z * clamp((_GrMap.y - .5) * 36, -1, 1); }
        struct G { float3 c; float3 g; float h, s, sky; float3 own; float up; };          // colour, slope of the height, height m, smoothness, open sky; own, up: slope and height of the rock's small picture alone
        struct T { float4 a, b; };
        // the ice sheets (snow line at sea level): snow the wind has carved, bare blue ice it has swept clean, fields of crevasses. All drawn, none raised: wheels stand on the game's flat ground
        float4 _GrSun;          // sine of the sun's height over the camera's horizon
        // cloud over a point: _GrSky (MiniSystemGround.cs, Sky) round the camera; 0 open sky, 1 hidden. _GrSkyOff: test only
        sampler2D _GrSky; float4 _GrSkyM, _GrSkyX, _GrSkyZ; float _GrSkyOff;
        float Clouded(float3 world, float alt) { float3 d = world - _GrEye.xyz; float4 c = tex2Dlod(_GrSky, float4((float2(dot(d, _GrSkyX.xyz), dot(d, _GrSkyZ.xyz)) - _GrSkyM.xy) * _GrSkyM.z + .5, 0, 0)); float l = clamp(alt / 2000, 0, 3); return (1 - _GrSkyOff) * lerp(lerp(lerp(c.r, c.g, saturate(l)), c.b, saturate(l - 1)), c.a, saturate(l - 2)); }
        float Noise(float2 x, int k) { x += _GrF[k].xz; int2 i = (int2)floor(x); float2 f = x - i, u = f * f * f * (f * (f * 6 - 15) + 10); i += (int2)_GrI[k].xz; return lerp(lerp(dot(Dir(int3(i, k)).xy, f), dot(Dir(int3(i + int2(1,0), k)).xy, f - float2(1,0)), u.x), lerp(dot(Dir(int3(i + int2(0,1), k)).xy, f - float2(0,1)), dot(Dir(int3(i + 1, k)).xy, f - 1), u.x), u.y) * 1.5; }
        // ridges long in x (the wind), sharp crests: slope of their height. size: length, spacing, m; high: m
        float3 Ridges(float3 p, float2 size, float high, int k)
        {
            float2 x = p.xz / size; float e = .06; float3 v = float3(Noise(x, k), Noise(x + float2(e, 0), k), Noise(x + float2(0, e), k)); v = 1 - sqrt(v * v + .01); v *= v;
            return float3((v.y - v.x) / (e * size.x), v.x, (v.z - v.x) / (e * size.y)) * float3(high, 1, high);          // x, z: slope; y: 0 trough to 1 crest
        }
        // great beds of the cliffs, 27 and 8 m thick, here and there: hard ones stand out and are paler. Slope, height
        float4 Beds(float3 p, float alt, float w, out float tone)
        {
            float n = N3(p, float3(70, 40, 70), 4), m = N3(p, float3(11, 8, 11), 5); float4 r = 0; tone = 0; float size = 27; for (int k = 0; k < 2; k++)
            {
                float t = alt / size + (k ? 1.1 : .45) * n + (k ? .22 : .08) * m, i = floor(t), f = t - i, e = k ? .16 : .10, f0 = FADE(size * .5) * smoothstep(-.35, .35, k ? -n : n); float4 a = R4(H1(asuint(int3(i, 5 + k, 0)))), b = R4(H1(asuint(int3(i - 1, 5 + k, 0)))); float s = saturate(f / e), d = (a.x - b.x) * size * .22;
                r.w += f0 * (b.x * size * .22 + d * s * s * (3 - 2 * s)); r.y += f0 * clamp(d * 6 * s * (1 - s) / (e * size), -1.3, 1.3); tone += f0 * (lerp(b.x + b.y, a.x + a.y, s) * .5 - .5); size = 8;
            }
            return r;
        }
        // channels the water cut: waves across the slope, each corner of a lattice with its own, so they run downhill wherever the ground turns. x, z: slope for 1 m depth; w: 0 bed of a channel (sharp), 1 rib between two (round)
        float4 Gully(float3 p, float3 n, float size, float waves, int k, int by)
        {
            float2 o = normalize(float2(-n.z, n.x) + 1e-5), x = p.xz / size + _GrF[k].xz; int2 i = (int2)floor(x); float2 f = x - i; i += (int2)_GrI[k].xz; if (by > 1) { int2 j = (int2)floor((i + .5) / by); f = (i - j * by + f) / by; i = j; size *= by; } float2 u = f * f * f * (f * (f * 6 - 15) + 10), c = 0;          // by: cells of the pattern taken together
            for (int q = 0; q < 4; q++) { int2 v = int2(q & 1, q >> 1); float4 q4 = R4(H1(uint3(asuint(i + v), 31 + k + 9 * by))); float a = 6.2831853 * (dot(f - v, o) * waves * (.6 + .8 * q4.y) + q4.x), s, t; sincos(a, s, t); c += float2(t, s) * (v.x ? u.x : 1 - u.x) * (v.y ? u.y : 1 - u.y); }
            c /= max(length(c), .6); float h = sqrt(saturate(.5 - .5 * c.x) + .003); return float4(float3(o.x, 0, o.y) * (c.y / (4 * h) * waves * 6.2831853 / size), h);
        }
        // a picture laid out in hexagons, each piece from another place of it (Mikkelsen 2022). turn = 1: pieces turned too
        void One(sampler2D A, sampler2D B, float2 x, float2 dx, float2 dy, int2 v, float4 h, float turn, float size, float W, out float4 a, out float4 b)
        {
            float4 r = R4(H1(uint3(asuint(v + (int2)h.xy), 77))); float cs, sn; sincos(turn * r.z * 6.2831853, sn, cs); float2x2 m = float2x2(cs, -sn, sn, cs); float2 q = v - h.zw, mid = float2(q.x + .5 * q.y, .8660254 * q.y) * size; float2 uv = mul(m, x - mid) / W + r.xy; dx = mul(m, dx) / W; dy = mul(m, dy) / W;
            a = tex2Dgrad(A, uv, dx, dy); b = tex2Dgrad(B, uv, dx, dy); b.xy = mul(b.xy * 4 - 2, m);
        }
        T Pic(sampler2D A, sampler2D B, float2 x, float2 dx, float2 dy, float turn, float W, float4 h)
        {
            float size = W * .55; float2 s = float2(x.x - .57735027 * x.y, 1.15470054 * x.y) / size + h.zw; int2 b = (int2)floor(s); float3 t = float3(frac(s), 0); t.z = 1 - t.x - t.y; float g = step(0, -t.z), o = 2 * g - 1; float3 k = float3(-t.z * o, g - t.y * o, g - t.x * o); int2 v0 = b + (int)g, v1 = b + int2(g, 1 - g), v2 = b + int2(1 - g, g);
            float4 a0 = 0, a1 = 0, a2 = 0, b0 = 0, b1 = 0, b2 = 0; k = saturate((k - .12) / .64);
            [branch] if (k.x > 0) One(A, B, x, dx, dy, v0, h, turn, size, W, a0, b0); [branch] if (k.y > 0) One(A, B, x, dx, dy, v1, h, turn, size, W, a1, b1); [branch] if (k.z > 0) One(A, B, x, dx, dy, v2, h, turn, size, W, a2, b2);
            float3 e = k + .35 * float3(a0.w, a1.w, a2.w) * (k > 0); float top = max(e.x, max(e.y, e.z)) - .16; k *= max(e - top, 0); k /= dot(k, 1); T r; r.a = a0 * k.x + a1 * k.y + a2 * k.z; r.b = b0 * k.x + b1 * k.y + b2 * k.z; return r;          // the higher piece covers the lower
        }
        void RockAt(sampler2D A, sampler2D B, float3 p, float3 n, float3 dx, float3 dy, float W, int h, out float3 g, out float4 a, out float2 b)          // two of three sides; pieces not turned: beds stay level
        {
            float2 k = pow(abs(n.xz), 8); float up = pow(abs(n.y), 8) * .5; float3 q = float3(k.x, up, k.y); q = saturate(q / (q.x + q.y + q.z) - .2); q /= dot(q, 1); T t; a = 0; b = 0; g = 0;
            float4 ax = 0, ay = 0, az = 0; float2 bx = 0, by = 0, bz = 0; float3 gx = 0, gy = 0, gz = 0;
            [branch] if (q.x > 0) { t = Pic(A, B, p.zy, dx.zy, dy.zy, 0, W, _GrH[h]); ax = t.a; bx = t.b.zw; gx = float3(0, t.b.y, t.b.x); }
            [branch] if (q.y > 0) { t = Pic(A, B, p.xz, dx.xz, dy.xz, 1, W, _GrH[h + 1]); ay = t.a; by = t.b.zw; gy = float3(t.b.x, 0, t.b.y); }
            [branch] if (q.z > 0) { t = Pic(A, B, p.xy, dx.xy, dy.xy, 0, W, _GrH[h + 2]); az = t.a; bz = t.b.zw; gz = float3(t.b.xy, 0); }
            float3 e = q + .6 * float3(ax.w, ay.w, az.w) * (q > 0); q *= max(e - max(e.x, max(e.y, e.z)) + .3, 0); q /= dot(q, 1); a = q.x * ax + q.y * ay + q.z * az; b = q.x * bx + q.y * by + q.z * bz; g = q.x * gx + q.y * gy + q.z * gz;          // here too the higher covers the lower: a mean of two pictures is a blur
        }
        // from far off (frag, Rock): WILD how far ribs and beds stray from regular, RIBS how strong the ribs, CALM how much of the large picture's blotches they replace
        #define WILD 1.5
        #define RIBS .65
        #define CALM .1
        G Rock(float3 p, float alt, float3 n, float steep, float3 dx, float3 dy)
        {
            // close: the rock's picture (4 m) on the cliff's (64 m); far: the cliff's on itself 6 times as large
            G o; float3 g = 0, g2, g3; float4 a = float4(.5, .5, .5, .5), a2, a3; float2 b = float2(.14, .85), b2, b3; float t, w = max(length(dx), length(dy)), near = 1 - smoothstep(.10, .35, w), far = smoothstep(.2, 1.1, w); float more = max(1, Least / max(w, 1e-4)); RockAt(_CliffA, _CliffB, p, n, dx * more, dy * more, _CliffM.x, 3, g2, a2, b2);
            float up = _CliffM.y * lerp(.07, .20, smoothstep(.85, .65, steep));
            [branch] if (near > 0) { RockAt(_RockA, _RockB, p, n, dx, dy, _RockM.x, 0, g, a, b); a = lerp(.5, a, near); b = lerp(float2(.14, .85), b, near); g *= near;
                float fine = 1 - smoothstep(.003, .010, sqrt(length(dx) * length(dy))); [branch] if (fine > 0) { float3 g4; float4 a4; float2 b4; RockAt(_RockA, _RockB, p, n, dx, dy, _RockM.x / 7, 10, g4, a4, b4); a.rgb *= lerp(1, a4.rgb * 2, .7 * fine); g += g4 * 1.1 * fine; b.y *= lerp(1, b4.y, .5 * fine); } }          // grain, within some 3 m
            float4 be = Beds(p, alt, w, t); o.c = _RockC * a.rgb * 2 * lerp(1, a2.rgb * 2, .85); o.g = g2 + be.xyz; o.sky = b.y * b2.y;
            float calm = smoothstep(1.5, 5, w);          // a pixel some m: the large picture, which lies any way round, gives way to the ribs and strata of frag
            [branch] if (far > 0) { RockAt(_CliffA, _CliffB, p, n, dx, dy, _CliffM.x * 6, 7, g3, a3, b3); o.c *= lerp(1, a3.rgb * 2, .55 * far * (1 - .45 * CALM * calm)); o.g += g3 * far * (1 - .55 * CALM * calm); o.sky *= lerp(1, b3.y, .8 * far); o.g *= lerp(1, .65, far); }
            float e = smoothstep(-.45, .55, N3(p, float3(13, 7, 13), 6) + .5 * N3(p, float3(3.1, 2, 3.1), 7)); o.c *= 1 + BedsK * t; o.own = g * lerp(.7, 1.25, e); o.g += o.own; o.up = .8 * (a.w - .5) * _RockM.y;          // e: broken or worn smooth
            o.h = o.up + (a2.w - .55) * up; o.s = lerp(b.x, b2.x, .4); return o;          // where one can stand the cliff's great steps are drawn, not raised: feet and wheels stand on the game's flat ground
        }
        G Meadow(float3 p, float3 dx, float3 dy) { G o = (G)0; T t = Pic(_MeadowA, _MeadowB, p.xz, dx.xz, dy.xz, 1, _MeadowM.x, _GrH[6]); o.c = _MeadowC * t.a.rgb * 2; o.g = float3(t.b.x, 0, t.b.y); o.h = (t.a.w - .4) * _MeadowM.y; o.s = t.b.z; o.sky = t.b.w; return o; }
        // bare rock on gentler ground too: the map paints it grey there, and no grass may stand
        float Stony(float4 c) { float m = max(c.r, max(c.g, c.b)), l = min(c.r, min(c.g, c.b)); return saturate((.27 - (m - l) / max(m, .01)) * 12) * saturate((.56 - m) * 10) * saturate((.5 - c.a) * 5); }
        // t: how rocky, below 0 turf, above rock
        G Look(float3 p, float alt, float3 n, float steep, float t, float3 dx, float3 dy, out float rock)
        {
            G r = (G)0, m = (G)0; r.h = m.h = -9; [branch] if (t > -1.3) r = Rock(p, alt, n, steep, dx, dy); [branch] if (t < 1.3) m = Meadow(p, dx, dy);
            float k = t <= -1.3 ? 0 : t >= 1.3 ? 1 : saturate(.5 + 1.5 * t + 2.8 * clamp(r.h, -.5, .5)); G o; o.c = lerp(m.c, r.c, k); o.g = lerp(m.g, r.g, k); o.h = lerp(t > -1.3 ? m.h - .05 * saturate(t + 1.3) : m.h, r.h, k); o.s = lerp(m.s, r.s, k); o.sky = lerp(m.sky, r.sky, k); o.own = r.own; o.up = r.up; rock = k; return o;          // soil and turf lie in the rock's hollows
        }
        float Bare(float3 p, float w, float alt, float steep, float4 c, float3 b) { return max(max(Rocky(steep, b), (Stony(c) + .25 * b.y - .5) * 5), Crag(p, w, steep, Moor(alt, Kinds(p, b)), b)); }
        struct A { float4 v : POSITION; float3 n : NORMAL; float4 c : COLOR; }; struct C { float3 p : TEXCOORD0; float3 n : NORMAL; float4 c : COLOR; };          // p, n: world. c.a: over .5 grass may stand (KerbinPlants)
        struct I { float4 pos : SV_POSITION; float3 p : TEXCOORD0; float3 n : NORMAL; float4 c : COLOR; }; struct K { float e[3] : SV_TessFactor; float i : SV_InsideTessFactor; };
        C vert(A v) { C o; o.p = mul(unity_ObjectToWorld, v.v).xyz; o.n = UnityObjectToWorldNormal(v.n); o.c = v.c; return o; }
        float Edge(float3 a, float3 b) { float d = distance((a + b) / 2, _GrEye.xyz); return clamp(distance(a, b) * _GrEye.w / max(d, .5) / (SHADE ? 14 : 7) * (Far(d) > 0), 1, 64); }
        K cut(InputPatch<C, 3> v)
        {
            K k; k.e[0] = Edge(v[1].p, v[2].p); k.e[1] = Edge(v[2].p, v[0].p); k.e[2] = Edge(v[0].p, v[1].p); if (_Tess * _GrTess < .5) k.e[0] = k.e[1] = k.e[2] = 1; k.i = (k.e[0] + k.e[1] + k.e[2]) / 3;
            #if !SHADE
            float4 a = mul(UNITY_MATRIX_VP, float4(v[0].p, 1)), b = mul(UNITY_MATRIX_VP, float4(v[1].p, 1)), c = mul(UNITY_MATRIX_VP, float4(v[2].p, 1)); float3 x = float3(a.x, b.x, c.x), y = float3(a.y, b.y, c.y), w = float3(a.w, b.w, c.w) + 4;          // out of sight
            if (all(x > w) || all(-x > w) || all(y > w) || all(-y > w) || all(w < 2)) k.e[0] = k.e[1] = k.e[2] = k.i = 0;
            #endif
            return k;
        }
        [domain("tri")] [partitioning("fractional_odd")] [outputtopology("triangle_cw")] [patchconstantfunc("cut")] [outputcontrolpoints(3)] C hull(InputPatch<C, 3> v, uint i : SV_OutputControlPointID) { return v[i]; }
        ENDCG
        Pass
        {
            Tags { "LightMode" = "Deferred" }
            Stencil { Ref 32 Comp Always Pass Replace }          // as Parallax's ground: tells the Deferred mod how to light it
            CGPROGRAM
            #pragma vertex vert
            #pragma hull hull
            #pragma domain dom
            #pragma fragment frag
            #pragma multi_compile _ UNITY_HDR_ON
            #include "Bend.cginc"
            void frag(I i, out half4 g0 : SV_Target0, out half4 g1 : SV_Target1, out half4 g2 : SV_Target2, out half4 g3 : SV_Target3)
            {
                float3 p = Rel(i.p), nw = normalize(i.n), up = UpAt(i.p), n = Turn(nw), dx = ddx(p), dy = ddy(p), b; float w = sqrt(max(length(dx) * length(dy), 1e-12)), rock, d = length(p), steep = dot(nw, up), alt = Alt(i.p); up = Turn(up); b = Patches(p, w);
                float4 kind = Kinds(p, b); float dry = kind.x, wet = kind.y, cold = kind.z, bad = kind.w, chalk = tex2Dlod(_GrLines, float4(_GrMap.xy + p.x * _GrMapD.xy + p.z * _GrMapD.zw, 0, 0)).b; BedsK = lerp(lerp(.45, 1.1, bad), .2, chalk);
                // channels, three sizes, the small ones run into the large; through rock and, weaker, through turf
                float cut = _Gully * smoothstep(.985, .80, steep), f0 = 0, f1 = 0, f2 = 0; float4 v0 = float4(0, 0, 0, .6), v1 = v0, v2 = v0; float3 m = n;
                [branch] if (cut > 0)
                {
                    #define SEEN(size) saturate(((size) / w - 11) / 18)          // finer ones run together with distance, or the mountain looks combed
                    f0 = cut * SEEN(204) * .9; f1 = cut * SEEN(68) * smoothstep(-.7, .3, b.x); f2 = cut * SEEN(19) * smoothstep(-.6, .4, -b.z); v0 = Gully(p, n, 170, 2.5, 0, 3); m = n - v0.xyz * 22 * f0;
                    [branch] if (f1 > 0) { v1 = Gully(p, m, 170, 2.5, 0, 1); m -= v1.xyz * 8 * f1; } [branch] if (f2 > 0) v2 = Gully(p, m, 47, 2.5, 1, 1);
                }
                float moor = Moor(alt, kind), crag = Crag(p, w, steep, moor, b); float t = max(max(Rocky(steep, b), (Stony(i.c) + .25 * b.y - .5) * 5), crag) + 1.5 * f0 * (v0.w - .6) + 1.7 * f1 * (v1.w - .6) + .8 * f2 * (v2.w - .6); G o = Look(p, alt, n, steep, t, dx, dy, rock);          // rock stands out on the ribs, turf climbs in the channels
                { float fray = .55 * clamp(o.h, -.5, .5) * rock + .16 * b.z + .10 * b.y; fray *= lerp(1, .25, smoothstep(100, 1500, d)); v0.w = saturate(v0.w + fray); v1.w = saturate(v1.w + fray); }          // no straight edges to a channel's bed
                // from far off the roughness is the mountain's build: ribs down the fall line (68 and 19 m apart, the finer running into the coarser) and level beds some 90 m thick
                float far = smoothstep(1.5, 5, w) * rock * smoothstep(.985, .90, steep);
                [branch] if (far > 0)
                {
                    // pushed about, so spacing and width change and the ribs wander; each size dies out in places of its own
                    float n0 = N2(p, 170, 0), n1 = N2(p, 47, 1), n3 = N3(p, float3(70, 40, 70), 4); float3 q = p + WILD * float3(30 * n0 + 12 * n1, 0, 28 * n3 + 5 * N3(p, float3(11, 8, 11), 5));
                    float4 r1 = Gully(q, m, 170, 2.5, 0, 1), r2 = Gully(q, m - r1.xyz * 14, 47, 2.5, 1, 1);
                    float ribs = far * RIBS, gap = saturate(.75 * WILD);
                    float k1 = ribs * FADE(68) * (1 - f1) * lerp(1, 1.6 * smoothstep(-.45, .45, .8 * n0 + .6 * n1), gap), k2 = ribs * FADE(19) * lerp(1, 1.6 * smoothstep(-.4, .45, n3 - .6 * n0), gap);
                    float at = (alt + WILD * (110 * N2(p, 2600, 9) + 30 * n0 + 10 * n1)) / 90 + .9 * N2(p, 800, 10) + .3 * n3, i0 = floor(at), t = saturate((at - i0) / .25), a0 = R4(H1(asuint(int3(i0 - 1, 21, 0)))).x, a1 = R4(H1(asuint(int3(i0, 21, 0)))).x, beds = far * FADE(36) * lerp(1, 1.5 * smoothstep(-.35, .45, n3 - .7 * n0 + .5 * N2(p, 800, 10)), gap);
                    o.g += r1.xyz * 10 * k1 + r2.xyz * 3 * k2; o.g.y += clamp((a1 - a0) * 5 * t * (1 - t), -1, 1) * beds;
                    o.c *= lerp(1, lerp(.72, 1.2, r1.w), k1) * lerp(1, lerp(.82, 1.12, r2.w), k2) * (1 + .7 * (lerp(a0, a1, t * t * (3 - 2 * t)) - .5) * beds);
                }
                // sides of the bumps: the picture lies lie there and would be drawn out into streaks, so it is laid on again from the side
                float3 q = p + n * o.up * Far(d), qx = ddx(q), qy = ddy(q), og = o.own - n * dot(o.own, n); float side = rock * smoothstep(.55, 1.3, length(og)) * saturate(2 - d / 15); [branch] if (side > 0) { float3 sg; float4 sa; float2 sb; RockAt(_RockA, _RockB, q, normalize(n - og), qx, qy, _RockM.x, 0, sg, sa, sb); o.c = lerp(o.c, _RockC * sa.rgb * 2 * lerp(1, o.c / _RockC, .25), side); o.g += .5 * side * sg; }
                float grass = smoothstep(.42, .58, i.c.a + .12 * b.y), full = lerp(.45 * grass, 1, rock); f0 *= full; f1 *= full; f2 *= full; float3 cutg = v0.xyz * 28 * f0 + v1.xyz * 11 * f1 + v2.xyz * 3 * f2;
                float bed = max(saturate(1 - 2.6 * v0.w) * f0, saturate(1 - 2.2 * v1.w) * f1), shade = lerp(1, lerp(.84, 1.08, v0.w), f0) * lerp(1, lerp(.82, 1.08, v1.w), f1) * lerp(1, lerp(.82, 1.07, v2.w), f2); o.c *= shade; o.sky *= lerp(1, lerp(.7, 1.04, v0.w), f0) * lerp(1, lerp(.65, 1.05, v1.w), f1) * lerp(1, lerp(.7, 1.05, v2.w), f2);
                o.c = lerp(o.c, _RockC * dot(o.c, .333) / dot(_RockC, .333) * float3(1.08, 1, .9), bed * .6 * rock); float f3 = cut * rock * SEEN(3.2) * smoothstep(0, .5, b.y); [branch] if (f3 > 0) o.c *= 1 - .30 * f3 * smoothstep(.45, .9, Gully(p, m, 13, 4, 2, 1).w);          // dark stains down the ribs
                // grassland where no blades are drawn: tussocks and patches from a picture, 32 m and 7 times as wide
                float3 turf = 1, tg = 0; float open = 1; [branch] if (rock < 1)
                {
                    float away = smoothstep(.12, .6, w), here = smoothstep(6, 45, d); T k = Pic(_TurfA, _TurfB, p.xz, dx.xz, dy.xz, 1, _TurfM.x, _GrH[13]); turf = lerp(1, k.a.rgb * 2, lerp(.25, .6, here)); tg = float3(k.b.x, 0, k.b.y) * lerp(.2, .45, here); open = lerp(1, k.b.w, .6 * here);
                    [branch] if (away > 0) { k = Pic(_TurfA, _TurfB, p.xz, dx.xz, dy.xz, 1, _TurfM.x * 7, _GrH[14]); turf *= lerp(1, k.a.rgb * 2, .6 * away); tg += float3(k.b.x, 0, k.b.y) * .6 * away; open *= lerp(1, k.b.w, .6 * away); }
                }
                turf = max(1 + (turf - 1) * lerp(1, 1.5, dry) * lerp(1, .6, cold), 0);
                // from above the picture's many colours read as speckled moss: nearer grey and weaker with distance, more so on the moor
                { float high = smoothstep(25, 160, d); turf = lerp(turf, dot(turf, .333), .65 * high); turf = lerp(turf, 1, lerp(.25, .5, moor) * high); tg *= 1 - .55 * high; }
                // icy: the map's ice, whatever the coarse snow line says near a warmer sea
                float4 map4 = tex2Dlod(_GrLines, float4(_GrMap.xy + p.x * _GrMapD.xy + p.z * _GrMapD.zw, 0, 0)); float2 lines = map4.rg * 4080; float icy = smoothstep(.15, .45, map4.a + .08 * b.x);
                float pale = smoothstep(.25, .55, min(i.c.r, min(i.c.g, i.c.b)) * _Light) * smoothstep(-1500, -700, alt - lines.r) * (1 - _GrOld);          // the map's own snow, near and above the snow line: our snow alone may be white there, or the map's level line shows through
                float3 base = i.c.rgb * _Light, map = base * (1 + float3(.16, -.02, -.14) * b.x * grass) * (1 + lerp(.10, .22, grass) * b.x) * lerp(1, shade * turf, grass), light = o.c / _MeadowC; float grey = dot(light, float3(.3, .6, .1));
                // under grass: the ground's own brown, where blades stand, less and less from 12 to 55 m, where blades and gaps run into one colour; the map's green beyond them and where they hide the ground anyway
                float blades = saturate((_Range - d) / (_Range * .4)), low = 1 - saturate(abs(dot(p, n)) / max(d, .01) * 3), brown = blades * (1 - .75 * low) * saturate(.85 - .5 * b.y) * lerp(1, .12, smoothstep(12, 60, d)); brown = grass * _Brown * max(brown, saturate(-b.y * 2.2 - .9) * saturate(1.6 - d / 70));
                brown = saturate(brown * lerp(1, 1.35, dry) * lerp(1, .7, wet));          // dry grass stands thinner
                brown = max(brown, .75 * grass * smoothstep(-1.5, -.2, t) * saturate(.7 - 1.2 * b.y));          // thin, stony turf next to rock
                brown *= lerp(1, .3, cold);          // in the cold moss hides the soil
                float3 soil = lerp(o.c, _MeadowC * 1.5 * turf, smoothstep(20, 90, d)), mead = lerp(map * lerp(grey, 1, .25 + .5 * smoothstep(20, 90, d)), lerp(soil, map * dot(soil, .333) / dot(map, .333), .3 + .5 * dry), brown), stone = o.c * .92 * lerp(1, lerp(base / max(dot(base, .3333), .02), 1, pale) * .9, lerp(.5, .9, max(bad, chalk))) * lerp(.85, 1.15, saturate(.5 + b.z));
                // one ground, set by how dry, wet and cold: lichen and rust in the cold, darker and glossier where wet
                mead = lerp(mead, dot(mead, .333) * float3(1.25, 1.32, 1.05), .7 * cold * smoothstep(.1, .5, b.z)); mead *= lerp(1, float3(1.07, .98, .92), cold * smoothstep(.1, .5, -b.z)) * lerp(1, .86, wet);
                float3 mp = 0; [branch] if (moor > 0) { mp = MoorPatches(p, w, b); mead = MoorTint(mead, mp, b, moor * grass); }
                // bare ground is the same again: sand where dry or at the sea (fine grain, ripples 32 cm apart), else gravelly; dark and wet at the water's edge
                float shore = 1 - smoothstep(4, 9, alt), sand = max(smoothstep(.5, .9, dry) * (1 - bad), shore) * (1 - grass) * (1 - rock), stony = max(cold, bad) * (1 - sand), damp = (1 - smoothstep(.3, 1.8, alt + .4 * b.y)) * (1 - grass) * (1 - rock);
                float2 at = p.xz / 4.1 + _GrF[3].xz; float phase = 6.2831853 * dot(at, float2(12, 5)) + 5 * b.x + 4 * N2(p, 4.1, 3) + 11 * N2(p, 13, 2), ripple = sand * saturate(1.5 - 12 * w) * smoothstep(-.35, .45, b.y - .4 * b.z);
                float3 plain = map * lerp(1, grey, lerp(lerp(.25, .6, stony), .1, sand)) * (1 + .045 * sin(phase) * ripple) * lerp(1, .68, damp); o.s = lerp(o.s, .45, damp); o.s = lerp(o.s, max(o.s, .2), wet * (1 - rock));
                float3 c = lerp(plain, mead, grass), g = o.g * lerp(lerp(lerp(lerp(.3, .8, stony), .08, sand), 1, grass), 1, rock) + float3(12, 0, 5) / 13 * (.18 * cos(phase) * ripple) + cutg + tg * grass * (1 - rock); g -= n * dot(g, n); float3 bumped = normalize(n - g); float lie = dot(bumped, up); o.sky *= lerp(1, open, grass * (1 - rock));
                // crags: grey, not tinted by the map's green, their edges drawn raised (slope of a step 2.5 m high)
                [branch] if (crag > -1.5)
                {
                    float core = smoothstep(-.4, .6, crag); stone = lerp(stone, o.c * float3(.90, .92, .95), core * (1 - bad) * (1 - chalk));
                    float h0 = saturate(.35 * crag + .4), hx = saturate(.35 * Crag(p + float3(2, 0, 0), w, steep, moor, b) + .4), hz = saturate(.35 * Crag(p + float3(0, 0, 2), w, steep, moor, b) + .4);
                    float3 cg = float3(hx - h0, 0, hz - h0) * 1.25; bumped = normalize(bumped - (cg - n * dot(cg, n))); lie = dot(bumped, up);
                    c = lerp(c, c * .75, smoothstep(-1.2, -.2, crag) * smoothstep(.2, -.4, crag));          // dark foot, where turf meets rock
                }
                // turf on the rock's ledges, near other turf and not far above the trees; then snow
                float ledge = rock * smoothstep(.70, .86, lie + .10 * b.x) * smoothstep(3.2, .6, t) * smoothstep(.02, .30, i.c.a) * smoothstep(900, 300, alt - lines.g); stone = lerp(stone, float3(.33, .37, .20) * lerp(.8, 1.15, saturate(dot(o.c, .333) * 1.6)) * lerp(1, float3(1.02, .82, .72), moor), lerp(.85, .5, moor) * ledge);
                // the map turns white at one height. Near it (500 m) we go by height and Wander alone, so the line wanders, and where Wander is high snow clings to steeper faces (or the lower edge is only the top of a wall); further off the map's white decides, as before. Here ribs and steep faces stay bare far above it, and snow reaches down in the channels and on ledges
                float wv = Wander(p, n) * (1 - _GrOld), white = smoothstep(.45, .75, min(base.r, min(base.g, base.b))), high = (alt - lines.r) / 900, raw = high < 0 ? high * 1.9 : high; high = lerp(raw, lerp(min(raw, -.08), max(high, lerp(.4, .12, rock)), white), max(smoothstep(.35, .7, abs(high)), _GrOld)) + wv; float hold = smoothstep(.52, .86, lie), snow = 0; [branch] if (high > -.8 && lines.r > 1)
                {
                    float hollow = f0 * (.62 - v0.w) * .8 + f1 * (.62 - v1.w) * .7 + f2 * (.6 - v2.w) * .3 + .25 * (1 - o.sky) * rock; snow = smoothstep(-.03, .05, high - .75 * (1 - hold) * (1 - .6 * saturate(wv * 2.5)) + hollow + .16 * b.x + .10 * b.y) * smoothstep(.40, .58, lie + .5 * hollow + .45 * clamp(wv, -.25, .4));
                }
                else snow = (lines.r > 1 ? white : 1) * hold;          // far below the line: the map's white. Line at the sea (polar ice): snow whatever the map paints
                snow = max(snow, white * hold * saturate(2 - lines.r / 150));          // a line near the sea: where the map is white it is ice, or the line's wandering lays bare soil on the ice's edge
                snow = max(snow, icy * hold);
                float3 firn = float3(.80, .83, .88) * (1 + .10 * b.x + .06 * b.y); firn = lerp(firn, max(firn, plain * white), smoothstep(4000, 20000, d)); stone = lerp(stone, firn, snow); c = lerp(lerp(c, firn, snow), o.c * .92, max(white, pale) * (1 - snow) * (1 - rock)); bumped = normalize(lerp(bumped, normalize(n - g * .4), snow)); o.s = lerp(o.s, .25, snow); o.sky = lerp(o.sky, max(o.sky, .8), snow);
                float sheet = snow * max(saturate(1 - lines.r / 200), icy) * (1 - rock) * smoothstep(.955, .99, steep), blue = 0;
                [branch] if (sheet > 0)
                {
                    // bare ice: patches some hundred m wide where the wind sweeps the snow off, cracked into plates
                    float swept = Noise(p.xz / 800, 10) + .6 * Noise(p.xz / 170, 0) + .25 * Noise(p.xz / 47, 1) + .10 * Noise(p.xz / 13, 2); blue = .88 * smoothstep(.22, .62, swept);
                    float3 slope = Ridges(p, float2(260, 70), 2.2, 13) * float3(1, 0, 1);          // drifts
                    float3 r1 = Ridges(p, float2(22, 5), .55, 11), r2 = Ridges(p, float2(7, 1.8), .17, 12); float k1 = FADE(5) * (1 - blue), k2 = FADE(1.8) * (1 - blue), in1 = smoothstep(-.35, .25, Noise(p.xz / 47, 1));          // sastrugi, in fields
                    slope += r1 * float3(1, 0, 1) * k1 * in1 + r2 * float3(1, 0, 1) * k2;
                    float3 white = firn * (1 + .16 * (r1.y - .4) * k1 * in1 + .14 * (r2.y - .4) * k2);
                    float crack = 1 - smoothstep(.0, .06 + w / 6, abs(Noise(p.xz / 13, 2) + .25 * Noise(p.xz / 4.1, 3))), vein = smoothstep(-.5, .5, Noise(p.xz / 47, 1));
                    float3 glace = lerp(float3(.36, .56, .74), float3(.52, .70, .83), vein) * (1 - .22 * crack * FADE(13)) + .12 * crack * smoothstep(.2, .6, Noise(p.xz / 21, 8)) * FADE(13);
                    float3 ice = lerp(white, glace, blue);
                    // crevasses: fields a km or two wide, long cracks side by side some 47 m apart, opening and closing, half of them bridged by snow
                    float field = smoothstep(.16, .42, Noise(p.xz / 2600, 9) + .3 * Noise(p.xz / 800, 10));
                    [branch] if (field > 0)
                    {
                        float2 at = p.xz / 47 + _GrF[1].xz; float u = at.x + .9 * Noise(p.xz / 170, 0) + .12 * Noise(p.xz / 13, 2), d1 = abs(frac(u) - .5) * 47, open = saturate(.55 + 1.6 * Noise(p.xz / 70, 4)) * field, half = 3.8 * open, soft = max(w * .7, .15);
                        float gap = open * saturate((half - d1) / soft + .5) * min(1, 2 * half / max(w, 1e-3)), lip = field * saturate(1 - abs(d1 - half - 1.2) / 2) * step(.01, open), sag = field * (1 - open) * saturate(1 - d1 / 5);
                        float3 deep = lerp(float3(.30, .55, .72), float3(.015, .07, .16), saturate((half - d1) / max(half, .1) * 1.4));
                        ice = lerp(ice, deep, gap); ice *= 1 + .05 * lip - .10 * sag; slope.x += sign(frac(u) - .5) * (.5 * saturate(1 - abs(d1 - half) / (1 + w)) * open + .12 * sag) * FADE(20); slope *= 1 - gap; o.sky *= 1 - .6 * gap;
                    }
                    stone = lerp(stone, ice, sheet); c = lerp(c, ice, sheet);
                    bumped = normalize(lerp(bumped, normalize(n - float3(slope.x, 0, slope.z)), sheet)); o.s = lerp(o.s, lerp(.25, .62, blue), sheet);
                }
                c = lerp(c, stone, rock); n = bumped;
                // the ice's walls, at the sea above all: layers of old snow lying level, bluer towards the water
                float face = icy * smoothstep(.98, .93, steep) * saturate((220 - alt) / 60);
                [branch] if (face > 0)
                {
                    float along = p.x + p.z, bed = N3(p, float3(70, 40, 70), 4), thin = N3(p, float3(3.1, 2, 3.1), 7) * FADE(2), split = N2(p, 13, 2);
                    float layer = sin(alt * .9 + 7 * bed) * FADE(7) + .6 * sin(alt * 2.6 + 11 * bed) * FADE(2.4);
                    float3 wall = lerp(float3(.48, .66, .78), float3(.80, .85, .90), smoothstep(0, 42, alt + 14 * split)) * (1 + .07 * layer + .08 * thin + .08 * b.x);
                    wall = lerp(wall, float3(.80, .83, .88), smoothstep(.955, .99, steep));          // snow lies on what leans back
                    c = lerp(c, wall, face); n = normalize(lerp(n, Turn(nw), .7 * face)); snow = max(snow, face); o.sky = lerp(o.sky, .85, face); o.s = lerp(o.s, .45, face);
                }
                SurfaceOutputStandardSpecular s = (SurfaceOutputStandardSpecular)0; UnityStandardData u; u.diffuseColor = saturate(c); u.occlusion = lerp(1, saturate(lerp(o.sky + .2 + 4 * w, .38 + .72 * o.sky, rock)), max(grass, rock)); u.specularColor = .02; u.smoothness = o.s; u.normalWorld = Back(n); UnityStandardDataToGbuffer(u, g0, g1, g2);
                g3 = half4(_Sky * u.diffuseColor * max(0, ShadeSH9(half4(u.normalWorld, 1))) * u.occlusion, 1);
                // snow under a low sun: light goes in and out of it and the whole blue sky shines on it, or it looks like brown earth. Nothing at night, nor under cloud: there is no blue sky there, and the exposure opens so far that the fill glows
                g3.rgb += u.diffuseColor * u.occlusion * snow * float3(.17, .23, .34) * smoothstep(-.03, .15, _GrSun.x) * (1 - .7 * smoothstep(.25, .7, _GrSun.x)) * (1 - Clouded(i.p, alt));
                #ifndef UNITY_HDR_ON
                g3.rgb = exp2(-g3.rgb);
                #endif
            }
            ENDCG
        }
        Pass
        {
            Tags { "LightMode" = "ShadowCaster" }          // bent like the ground itself, or the ground would lie in the shadow of its own flat mesh
            CGPROGRAM
            #pragma vertex vert
            #pragma hull hull
            #pragma domain dom
            #pragma fragment sf
            #include "Bend.cginc"
            float4 sf(I i) : SV_Target { return 0; }
            ENDCG
        }
    }
}
