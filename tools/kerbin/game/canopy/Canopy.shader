// Woods too far off for single trees: layers between the wood's floor and its treetops (CanopyMesh.cs), each cut down to the crowns that reach it. The pictures are Parallax's own trees seen
// from above (lab/): _Broad, _Needle = colour, height in alpha; _BroadN, _NeedleN = slope in rg, light that gets down there in b, and in alpha a noise that is spread evenly from 0 to 1.
// Close to the camera it gives way to the trees, crown by crown.
Shader "MiniSystem/Canopy"
{
    Properties
    {
        _Broad("Broadleaf", 2D) = "gray" {} _Needle("Needle", 2D) = "gray" {} _BroadN("Broadleaf slope", 2D) = "gray" {} _NeedleN("Needle slope", 2D) = "gray" {}
        _Woods("Oak, pine: over 0 they stand; or density, share of needle trees", 2D) = "black" {}
        _Range("From, to (m)", Vector) = (2200, 2750, 0, 0) _Map("Colour of the map: from, to (m), share", Vector) = (5000, 25000, .6, 0)
    }
    SubShader
    {
        Tags { "RenderType" = "TransparentCutout" "Queue" = "Geometry+10" }
        Cull Off
        Stencil { Ref 32 Comp Always Pass Replace }      // as Parallax's trees and ground: tells the Deferred mod how to light it
        CGPROGRAM
        #pragma surface surf StandardSpecular vertex:vert exclude_path:prepass noforwardadd nolightmap nodynlightmap nodirlightmap nometa
        #pragma target 4.0
        sampler2D _Broad, _Needle, _BroadN, _NeedleN; sampler2D_float _Woods; float4 _Range, _Map;
        float _TreeTint;
        struct Input { float4 crown; float3 place; float3 tint; float4 wood : COLOR; float3 worldPos; };
        // two noises, each spread evenly over 0..1 and turned against the other so that their tiles never fall together; the sum is spread evenly again.
        // All factors are 64ths: a quad's uv starts at a multiple of 64 (KerbinGround.cs), so the noise runs on unbroken from quad to quad
        float even(float2 u, float4 a, float4 b) { float s = tex2Dbias(_BroadN, float4(dot(u, float2(a.x, -a.y)), dot(u, a.yx), 0, -2)).a + tex2Dbias(_NeedleN, float4(dot(u, b.xy), dot(u, float2(-b.y, b.x)), 0, -2)).a; return s < 1 ? s * s * .5 : 1 - (2 - s) * (2 - s) * .5; }
        // Chance that belongs to the place on the ground, not to the pixel: a pattern fixed to the screen stands still while the woods move under it, and shimmers. Cells of 8 m (a crown) and up, always `least` pixels wide, from one size to the next without a jump
        // (Wyman and McGuire, Hashed Alpha Testing), spread evenly over 0..1. A quad's uv starts at a multiple of 64 tiles = 4096 cells: the same chance on both sides of its border
        float cell(float2 uv, float level, uint seed) { uint side = 4096u >> (uint)level; uint2 c = (uint2)floor(uv * exp2(6 - level) + 4096) & (side - 1); uint h = (c.x * 1597334677u) ^ (c.y * 3812015801u) ^ ((uint)level * 2654435761u + seed * 974711u); h = (h ^ (h >> 15)) * 2246822519u; h = (h ^ (h >> 13)) * 3266489917u; return (h ^ (h >> 16)) * 2.3283064e-10; }
        float chance(float2 uv, float pixel, float least, uint seed)
        {
            float l = clamp(log2(max(pixel * least, 8) / 8), 0, 9), t = frac(l), x = lerp(cell(uv, floor(l), seed), cell(uv, floor(l) + 1, seed), t), m = min(t, 1 - t);
            return m < .001 ? x : x < m ? x * x / (2 * m * (1 - m)) : x < 1 - m ? (x - .5 * m) / (1 - m) : 1 - (1 - x) * (1 - x) / (2 * m * (1 - m));
        }
        void vert(inout appdata_full v, out Input o) { UNITY_INITIALIZE_OUTPUT(Input, o); o.crown = v.texcoord; o.place = v.texcoord1.xyz; o.tint = lerp(1, v.texcoord2.xyz, _TreeTint); v.color.rgb *= o.tint / max(v.texcoord2.xyz, .05); }
        void surf(Input i, inout SurfaceOutputStandardSpecular o)
        {
            float2 uv = i.crown.xy; float pixel = max(length(ddx(uv)), length(ddy(uv))) * 512, away = distance(_WorldSpaceCameraPos, i.worldPos); clip(smoothstep(_Range.x, _Range.y, away) - chance(uv, pixel, 4, 1) - .001);
            float4 n = tex2D(_BroadN, uv), m = tex2D(_NeedleN, uv);
            // near and middle: the very mask by which the trees are placed, from the mesh (z = 0) or as a picture (z = 2); far: density and share of needle trees, from the mesh (z = 1) or a picture (z = 3), broken into patches like that mask's. From so high up that a pixel holds whole patches, the density is spread over the pixels
            float needle; float2 wood = i.place.xy;
            if (i.place.z > 1.5) wood = tex2Dlod(_Woods, float4(wood, 0, 0)).rg; float wide = smoothstep(25, 90, pixel);
            if (i.place.z > 2.5 || i.place.z > .5 && i.place.z < 1.5) { clip(wood.x - lerp(even(uv, float4(58, 21, 0, 0) / 64, float4(50, 45, 0, 0) / 64), chance(uv, pixel, 1.5, 2), wide)); needle = wood.y - lerp(even(uv.yx, float4(33, 12, 0, 0) / 64, float4(28, 25, 0, 0) / 64), chance(uv, pixel, 1.5, 3), wide) > 0; }
            else { clip(max(wood.x, wood.y)); needle = wood.y > wood.x; }
            float4 c = needle ? tex2D(_Needle, uv) : tex2D(_Broad, uv); if (needle) n = m;
            clip(c.a - i.crown.z);
            float3 mean = needle ? tex2Dlod(_Needle, float4(uv, 0, 12)).rgb : tex2Dlod(_Broad, float4(uv, 0, 12)).rgb;          // far off the wood takes on the map's colour, which is also what orbit shows
            c.rgb *= i.tint * lerp(1, i.wood.rgb / max(mean * i.tint, .02), _Map.z * smoothstep(_Map.x, _Map.y, away));
            c.rgb *= needle ? float3(.90, .87, .92) : float3(.89, .88, .89);        // measured against single trees, lab/compare.py
            float2 s = (n.rg * 2 - 1) * .6; o.Normal = normalize(float3(s, sqrt(saturate(1 - dot(s, s))) + .15));
            // after rain EVE lays puddles, mirrors of a white sky, on all that faces straight up: no crown may (flat pictures of trees: KerbinTrees.cs, Dry). Leaning each patch another way leaves the light as it is
            float2 lean; sincos(6.2832 * chance(uv, pixel, 2, 4), lean.x, lean.y); if (o.Normal.z > .97) o.Normal = float3(lean * .243, .97);
            float deep = saturate(1 - (c.a - i.crown.w) * 1.2);
            o.Albedo = c.rgb * lerp(.72, 1.06, deep); o.Occlusion = lerp(.65, 1, n.b * deep); o.Smoothness = 0; o.Specular = 0;        // none, as Parallax's trees: the usual 4 % of a blue sky is more than dark needles have of their own, and turned the woods teal
            o.Alpha = 1;
        }
        ENDCG
    }
}
