Shader "MiniSystem/Ground"
{
    Properties { _RockA("", 2D) = "grey" {} _RockB("", 2D) = "grey" {} _MeadowA("", 2D) = "grey" {} _MeadowB("", 2D) = "grey" {} }
    SubShader
    {
        Tags { "RenderType" = "Opaque" }
        CGINCLUDE
        #pragma target 5.0
        #ifdef UNITY_PASS_SHADOWCASTER
        #define SHADE 1
        #else
        #define SHADE 0
        #endif
        #include "UnityCG.cginc"
        #include "UnityPBSLighting.cginc"
        #include "Ground.cginc"
        float _Kind, _Brown, _Range, _Tess; float3 _Eye;          // kind 0: by slope, 1: meadow, 2: rock. Brown: colour of what lies under grass. Range: blades are drawn this far, m
        struct A { float4 v : POSITION; float3 n : NORMAL; float4 c : COLOR; }; struct C { float3 p : TEXCOORD0; float3 n : NORMAL; float4 c : COLOR; };          // c.a: how much grass
        struct I { float4 pos : SV_POSITION; float3 p : TEXCOORD0; float3 n : NORMAL; float4 c : COLOR; }; struct K { float e[3] : SV_TessFactor; float i : SV_InsideTessFactor; };
        C vert(A v) { C o; o.p = v.v.xyz; o.n = v.n; o.c = v.c; return o; }
        float Far(float d) { return saturate(1.25 - d / 100); }          // bumps: whole to 25 m, none from 125 m
        float Edge(float3 a, float3 b) { float d = distance((a + b) / 2, _Eye); return clamp(distance(a, b) * unity_CameraProjection._m11 * _ScreenParams.y / 2 / max(d, .5) / 7 * (Far(d) > 0), 1, 64); }
        K cut(InputPatch<C, 3> v) { K k; k.e[0] = Edge(v[1].p, v[2].p); k.e[1] = Edge(v[2].p, v[0].p); k.e[2] = Edge(v[0].p, v[1].p); if (_Tess < .5) k.e[0] = k.e[1] = k.e[2] = 1; k.i = (k.e[0] + k.e[1] + k.e[2]) / 3; return k; }
        [domain("tri")] [partitioning("fractional_odd")] [outputtopology("triangle_cw")] [patchconstantfunc("cut")] [outputcontrolpoints(3)] C hull(InputPatch<C, 3> v, uint i : SV_OutputControlPointID) { return v[i]; }
        float Rocky(float3 n, float3 b) { return _Kind > 1.5 ? 1 : _Kind > .5 ? 0 : smoothstep(.93, .84, normalize(n).y + .05 * b.y); }
        G Look(float3 p, float3 n, float3 dx, float3 dy, float w, float3 b, out float rock)
        {
            G r = (G)0, m = (G)0; r.h = m.h = -9; rock = Rocky(n, b);
            #if LIVE
            [branch] if (rock > 0) r = LiveRock(p, w); [branch] if (rock < 1) m = LiveMeadow(p, w);
            #else
            [branch] if (rock > 0) r = PicRock(p, n, dx, dy); [branch] if (rock < 1) m = PicMeadow(p, dx, dy);
            #endif
            // soil lies in the rock's hollows
            float k = rock <= 0 ? 0 : rock >= 1 ? 1 : saturate((rock * 2 - 1) * 1.3 + .5 + 2.2 * r.h); G o; o.c = lerp(m.c, r.c, k); o.g = lerp(m.g, r.g, k); o.h = lerp(rock > 0 ? m.h - .1 * rock : m.h, r.h, k); o.s = lerp(m.s, r.s, k); o.sky = lerp(m.sky, r.sky, k); rock = k; return o;
        }
        [domain("tri")] I dom(K k, const OutputPatch<C, 3> v, float3 b : SV_DomainLocation)
        {
            I o; o.p = v[0].p * b.x + v[1].p * b.y + v[2].p * b.z; o.n = normalize(v[0].n * b.x + v[1].n * b.y + v[2].n * b.z); o.c = v[0].c * b.x + v[1].c * b.y + v[2].c * b.z; float3 at = o.p; float d = distance(at, _Eye), f = Far(d);
            #if !FLAT
            if (_Tess > .5 && f > 0) { float w = d * 14 / (unity_CameraProjection._m11 * _ScreenParams.y), r; at += o.n * f * Look(o.p, o.n, float3(w, 0, 0), float3(0, w * .7, w), w, Patches(o.p, w), r).h; }
            #endif
            o.pos = mul(UNITY_MATRIX_VP, float4(at - (SHADE ? o.n * .05 : 0), 1)); if (SHADE) o.pos = UnityApplyLinearShadowBias(o.pos); return o;
        }
        ENDCG
        Pass
        {
            Tags { "LightMode" = "Deferred" }
            CGPROGRAM
            #pragma vertex vert
            #pragma hull hull
            #pragma domain dom
            #pragma fragment frag
            #pragma multi_compile _ LIVE FLAT
            #pragma multi_compile _ UNITY_HDR_ON
            void frag(I i, out half4 g0 : SV_Target0, out half4 g1 : SV_Target1, out half4 g2 : SV_Target2, out half4 g3 : SV_Target3)
            {
                float3 n = normalize(i.n); SurfaceOutputStandardSpecular s = (SurfaceOutputStandardSpecular)0; s.Albedo = i.c.rgb; s.Occlusion = 1;
                #if !FLAT
                float3 dx = ddx(i.p), dy = ddy(i.p), b; float w = sqrt(max(length(dx) * length(dy), 1e-12)), rock, d = distance(i.p, _Eye); b = Patches(i.p, w); G o = Look(i.p, n, dx, dy, w, b, rock); float3 up = float3(0, 1, 0);
                float3 map = i.c.rgb * (1 + float3(.10, -.02, -.10) * b.x * 1.6) * (1 + .22 * b.x), light = o.c / _MeadowC; float grey = dot(light, float3(.3, .6, .1));
                // under grass: the ground's own brown, where blades stand, less and less from 12 to 55 m, where blades and gaps run into one colour; the map's green beyond them and where they hide the ground anyway
                float blades = i.c.a * saturate((_Range * .98 - d) / (_Range * .3)), low = 1 - saturate(abs(dot(normalize(i.p - _Eye), n)) * 3), brown = _Brown * blades * (1 - .75 * low) * saturate(.85 - .5 * b.y) * lerp(1, .22, smoothstep(12, 55, d)); brown = max(brown, _Brown * saturate(-b.y * 2.2 - .9) * saturate(1.5 - d / 900));
                float3 mead = lerp(map * lerp(grey, 1, .25), lerp(o.c, map * dot(o.c, .333) / dot(map, .333), .3), brown); float3 stone = o.c * lerp(1, i.c.rgb / max(dot(i.c.rgb, .3333), .02) * .9, .5) * lerp(.85, 1.15, saturate(.5 + b.z));
                s.Albedo = lerp(mead, stone, rock); s.Smoothness = o.s; s.Occlusion = o.sky; s.Specular = .03; float3 g = o.g - n * dot(o.g, n); n = normalize(n - g);
                #endif
                s.Normal = n; UnityStandardData u; u.diffuseColor = s.Albedo; u.occlusion = s.Occlusion; u.specularColor = s.Specular; u.smoothness = s.Smoothness; u.normalWorld = n; UnityStandardDataToGbuffer(u, g0, g1, g2);
                g3 = half4(s.Albedo * max(0, ShadeSH9(half4(n, 1))) * s.Occlusion, 1);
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
            #pragma multi_compile _ LIVE FLAT
            float4 sf(I i) : SV_Target { return 0; }
            ENDCG
        }
    }
}
