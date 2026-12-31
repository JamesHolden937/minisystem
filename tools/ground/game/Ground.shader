// The ground close up: meadow and rock from pictures made by ../make.cpp, laid out so that nothing repeats, large patches and the cliffs' beds by live noise, real bumps to 125 m. Drawn on Parallax's tiles (MiniSystemGround.cs).
// Sand, snow, desert, sea bed: only the map's colour with a little of the meadow's relief, until they have pictures of their own.
Shader "MiniSystem/Ground"
{
    Properties { _RockA("", 2D) = "grey" {} _RockB("", 2D) = "grey" {} _CliffA("", 2D) = "grey" {} _CliffB("", 2D) = "grey" {} _MeadowA("", 2D) = "grey" {} _MeadowB("", 2D) = "grey" {} _Brown("", Float) = 1 _Tess("", Float) = 1 _Range("", Float) = 200 _Light("", Float) = 1.03 _Sky("", Float) = 0 _RockM("", Vector) = (4,1,0,0) _CliffM("", Vector) = (64,13,0,0) _CliffC("", Vector) = (.39,.37,.35,0) _Gully("", Float) = 1 _MeadowM("", Vector) = (2,.07,0,0) _RockC("", Vector) = (.4,.4,.4,0) _MeadowC("", Vector) = (.25,.2,.13,0) }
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
        sampler2D _RockA, _RockB, _CliffA, _CliffB, _MeadowA, _MeadowB; float4 _RockM, _CliffM, _MeadowM; float3 _RockC, _CliffC, _MeadowC; float _Sky, _Brown, _Tess, _Range, _Light, _Gully, _GrTess;          // M: width, height; C: mean colour
        float Far(float d) { return saturate(1.25 - d / 100); }          // bumps: whole to 25 m, none from 125 m
        struct G { float3 c; float3 g; float h, s, sky; float3 own; float up; };          // colour, slope of the height, height m, smoothness, open sky; own, up: slope and height of the rock's small picture alone
        struct T { float4 a, b; };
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
        G Rock(float3 p, float alt, float3 n, float steep, float3 dx, float3 dy)
        {
            // close: the rock's picture (4 m) on the cliff's (64 m); far: the cliff's on itself 6 times as large
            G o; float3 g = 0, g2, g3; float4 a = float4(.5, .5, .5, .5), a2, a3; float2 b = float2(.14, .85), b2, b3; float t, w = max(length(dx), length(dy)), near = 1 - smoothstep(.10, .35, w), far = smoothstep(.2, 1.1, w); float more = max(1, Least / max(w, 1e-4)); RockAt(_CliffA, _CliffB, p, n, dx * more, dy * more, _CliffM.x, 3, g2, a2, b2);
            float up = _CliffM.y * lerp(.07, .20, smoothstep(.85, .65, steep));
            [branch] if (near > 0) { RockAt(_RockA, _RockB, p, n, dx, dy, _RockM.x, 0, g, a, b); a = lerp(.5, a, near); b = lerp(float2(.14, .85), b, near); g *= near;
                float fine = 1 - smoothstep(.003, .010, sqrt(length(dx) * length(dy))); [branch] if (fine > 0) { float3 g4; float4 a4; float2 b4; RockAt(_RockA, _RockB, p, n, dx, dy, _RockM.x / 7, 10, g4, a4, b4); a.rgb *= lerp(1, a4.rgb * 2, .7 * fine); g += g4 * 1.1 * fine; b.y *= lerp(1, b4.y, .5 * fine); } }          // grain, within some 3 m
            float4 be = Beds(p, alt, w, t); o.c = _RockC * a.rgb * 2 * lerp(1, a2.rgb * 2, .85); o.g = g2 + be.xyz; o.sky = b.y * b2.y;
            [branch] if (far > 0) { RockAt(_CliffA, _CliffB, p, n, dx, dy, _CliffM.x * 6, 7, g3, a3, b3); o.c *= lerp(1, a3.rgb * 2, .55 * far); o.g += g3 * far; o.sky *= lerp(1, b3.y, .8 * far); o.g *= lerp(1, .65, far); }
            float e = smoothstep(-.45, .55, N3(p, float3(13, 7, 13), 6) + .5 * N3(p, float3(3.1, 2, 3.1), 7)); o.c *= 1 + .45 * t; o.own = g * lerp(.7, 1.25, e); o.g += o.own; o.up = .8 * (a.w - .5) * _RockM.y;          // e: broken or worn smooth
            o.h = o.up + (a2.w - .55) * up; o.s = lerp(b.x, b2.x, .4); return o;          // where one can stand the cliff's great steps are drawn, not raised: feet and wheels stand on the game's flat ground
        }
        G Meadow(float3 p, float3 dx, float3 dy) { G o = (G)0; T t = Pic(_MeadowA, _MeadowB, p.xz, dx.xz, dy.xz, 1, _MeadowM.x, _GrH[6]); o.c = _MeadowC * t.a.rgb * 2; o.g = float3(t.b.x, 0, t.b.y); o.h = (t.a.w - .4) * _MeadowM.y; o.s = t.b.z; o.sky = t.b.w; return o; }
        // bare rock on gentler ground too: the map paints it grey there, and no grass may stand
        float Stony(float4 c) { float m = max(c.r, max(c.g, c.b)), l = min(c.r, min(c.g, c.b)); return saturate((.27 - (m - l) / max(m, .01)) * 12) * saturate((.56 - m) * 10) * saturate((.5 - c.a) * 5); }
        G Look(float3 p, float alt, float3 n, float steep, float stony, float3 dx, float3 dy, float3 b, out float rock)
        {
            G r = (G)0, m = (G)0; r.h = m.h = -9; rock = max(smoothstep(.93, .84, steep + .05 * b.y), smoothstep(.3, .7, stony + .25 * b.y)); [branch] if (rock > 0) r = Rock(p, alt, n, steep, dx, dy); [branch] if (rock < 1) m = Meadow(p, dx, dy);
            float k = rock <= 0 ? 0 : rock >= 1 ? 1 : saturate((rock * 2 - 1) * 1.3 + .5 + 2.2 * clamp(r.h, -.5, .5)); G o; o.c = lerp(m.c, r.c, k); o.g = lerp(m.g, r.g, k); o.h = lerp(rock > 0 ? m.h - .1 * rock : m.h, r.h, k); o.s = lerp(m.s, r.s, k); o.sky = lerp(m.sky, r.sky, k); o.own = r.own; o.up = r.up; rock = k; return o;          // soil lies in the rock's hollows
        }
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
                float3 p = Rel(i.p), nw = normalize(i.n), n = Turn(nw), dx = ddx(p), dy = ddy(p), b; float w = sqrt(max(length(dx) * length(dy), 1e-12)), rock, d = length(p), steep = dot(nw, UpAt(i.p)); b = Patches(p, w); G o = Look(p, Alt(i.p), n, steep, Stony(i.c), dx, dy, b, rock);
                // sides of the bumps: the picture lies flat there and would be drawn out into streaks, so it is laid on again from the side
                float3 q = p + n * o.up * Far(d), qx = ddx(q), qy = ddy(q), og = o.own - n * dot(o.own, n); float side = rock * smoothstep(.55, 1.3, length(og)) * saturate(2 - d / 15); [branch] if (side > 0) { float3 sg; float4 sa; float2 sb; RockAt(_RockA, _RockB, q, normalize(n - og), qx, qy, _RockM.x, 0, sg, sa, sb); o.c = lerp(o.c, _RockC * sa.rgb * 2 * lerp(1, o.c / _RockC, .25), side); o.g += .5 * side * sg; }
                // channels, two sizes, the small ones run into the large; dark stains down the ribs
                float cut = _Gully * rock * smoothstep(.95, .78, steep); [branch] if (cut > 0)
                {
                    #define SEEN(size) saturate(((size) / w - 11) / 18)          // finer ones run together with distance, or the mountain looks combed
                    float f0 = cut * SEEN(204) * .9, f1 = cut * SEEN(68) * smoothstep(-.7, .3, b.x), f2 = cut * SEEN(19) * smoothstep(-.6, .4, -b.z), f3 = cut * SEEN(3.2) * smoothstep(0, .5, b.y); float4 g0 = Gully(p, n, 170, 2.5, 0, 3), g1 = float4(0, 0, 0, 1), g2 = g1; float3 m = n - g0.xyz * 22 * f0; o.g += g0.xyz * 28 * f0;
                    [branch] if (f1 > 0) { g1 = Gully(p, m, 170, 2.5, 0, 1); o.g += g1.xyz * 11 * f1; m -= g1.xyz * 8 * f1; } [branch] if (f2 > 0) { g2 = Gully(p, m, 47, 2.5, 1, 1); o.g += g2.xyz * 3 * f2; }
                    float bed = max(saturate(1 - 2.6 * g0.w) * f0, saturate(1 - 2.2 * g1.w) * f1); o.c *= lerp(1, lerp(.84, 1.08, g0.w), f0) * lerp(1, lerp(.82, 1.08, g1.w), f1) * lerp(1, lerp(.82, 1.07, g2.w), f2); o.sky *= lerp(1, lerp(.7, 1.04, g0.w), f0) * lerp(1, lerp(.65, 1.05, g1.w), f1) * lerp(1, lerp(.7, 1.05, g2.w), f2);
                    o.c = lerp(o.c, _RockC * dot(o.c, .333) / dot(_RockC, .333) * float3(1.08, 1, .9), bed * .6); [branch] if (f3 > 0) o.c *= 1 - .30 * f3 * smoothstep(.45, .9, Gully(p, m, 13, 4, 2, 1).w);
                }
                float grass = smoothstep(.42, .58, i.c.a + .12 * b.y); float3 base = i.c.rgb * _Light, map = base * (1 + float3(.10, -.02, -.10) * b.x * grass) * (1 + lerp(.10, .16, grass) * b.x), light = o.c / _MeadowC; float grey = dot(light, float3(.3, .6, .1));
                // under grass: the ground's own brown, where blades stand, less and less from 12 to 55 m, where blades and gaps run into one colour; the map's green beyond them and where they hide the ground anyway
                float blades = saturate((_Range - d) / (_Range * .4)), low = 1 - saturate(abs(dot(p, n)) / max(d, .01) * 3), brown = blades * (1 - .75 * low) * saturate(.85 - .5 * b.y) * lerp(1, .12, smoothstep(12, 60, d)); brown = grass * _Brown * max(brown, saturate(-b.y * 2.2 - .9) * saturate(1.6 - d / 70));
                float3 mead = lerp(map * lerp(grey, 1, .25), lerp(o.c, map * dot(o.c, .333) / dot(map, .333), .3), brown), plain = map * lerp(1, grey, .25), stone = o.c * .92 * lerp(1, base / max(dot(base, .3333), .02) * .9, .5) * lerp(.85, 1.15, saturate(.5 + b.z));
                float3 c = lerp(plain, mead, grass), g = o.g * lerp(lerp(.3, 1, grass), 1, rock); g -= n * dot(g, n); float3 bumped = normalize(n - g);
                // snow lies on the rock's ledges and in its channels, wherever it is not too steep
                float snow = smoothstep(.45, .75, min(base.r, min(base.g, base.b))) * rock; [branch] if (snow > 0) { float lies = snow * smoothstep(-.08, .10, dot(bumped, Turn(UpAt(i.p))) - .62 + .25 * (1 - o.sky)); stone = lerp(stone, plain, lies); bumped = normalize(lerp(bumped, normalize(n - g * .35), lies)); o.s = lerp(o.s, .25, lies); }
                c = lerp(c, stone, rock); n = bumped;
                SurfaceOutputStandardSpecular s = (SurfaceOutputStandardSpecular)0; UnityStandardData u; u.diffuseColor = saturate(c); u.occlusion = lerp(1, saturate(lerp(o.sky + .2 + 4 * w, .38 + .72 * o.sky, rock)), max(grass, rock)); u.specularColor = .02; u.smoothness = o.s; u.normalWorld = Back(n); UnityStandardDataToGbuffer(u, g0, g1, g2);
                g3 = half4(_Sky * u.diffuseColor * max(0, ShadeSH9(half4(u.normalWorld, 1))) * u.occlusion, 1);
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
