// Woods too far off for single trees: layers between the wood's floor and its treetops (CanopyMesh.cs), each cut down to the crowns that reach it. The pictures are Parallax's own trees seen
// from above (lab/): _Broad, _Needle = colour, height in alpha; _BroadN, _NeedleN = slope in rg, light that gets down there in b, and in alpha a noise that is spread evenly from 0 to 1.
// Close to the camera it gives way to the trees, pixel by pixel.
Shader "MiniSystem/Canopy"
{
    Properties
    {
        _Broad("Broadleaf", 2D) = "gray" {} _Needle("Needle", 2D) = "gray" {} _BroadN("Broadleaf slope", 2D) = "gray" {} _NeedleN("Needle slope", 2D) = "gray" {}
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
        sampler2D _Broad, _Needle, _BroadN, _NeedleN; float4 _Range, _Map;
        struct Input { float4 crown; float3 place; float4 wood : COLOR; float3 worldPos; float4 screenPos; };
        // two noises, each spread evenly over 0..1 and turned against the other so that their tiles never fall together; the sum is spread evenly again.
        // All factors are 64ths: a quad's uv starts at a multiple of 64 (KerbinGround.cs), so the noise runs on unbroken from quad to quad
        float even(float2 u, float4 a, float4 b) { float s = tex2Dbias(_BroadN, float4(dot(u, float2(a.x, -a.y)), dot(u, a.yx), 0, -2)).a + tex2Dbias(_NeedleN, float4(dot(u, b.xy), dot(u, float2(-b.y, b.x)), 0, -2)).a; return s < 1 ? s * s * .5 : 1 - (2 - s) * (2 - s) * .5; }
        void vert(inout appdata_full v, out Input o) { UNITY_INITIALIZE_OUTPUT(Input, o); o.crown = v.texcoord; o.place = v.texcoord1.xyz; }
        void surf(Input i, inout SurfaceOutputStandardSpecular o)
        {
            float2 px = floor(i.screenPos.xy / i.screenPos.w * _ScreenParams.xy); float grain = frac(52.9829189 * frac(dot(px, float2(.06711056, .00583715))));
            float away = distance(_WorldSpaceCameraPos, i.worldPos); clip(smoothstep(_Range.x, _Range.y, away) - grain - .001);
            float2 uv = i.crown.xy; float4 n = tex2D(_BroadN, uv), m = tex2D(_NeedleN, uv);
            // near: the very mask by which the trees are placed; far: density and share of needle trees, broken into patches like that mask's
            clip(i.place.x - i.place.z * even(uv, float4(58, 21, 0, 0) / 64, float4(50, 45, 0, 0) / 64));
            float needle = i.place.y - i.place.z * even(uv.yx, float4(33, 12, 0, 0) / 64, float4(28, 25, 0, 0) / 64) > 0;
            float4 c = needle ? tex2D(_Needle, uv) : tex2D(_Broad, uv); if (needle) n = m;
            clip(c.a - i.crown.z);
            float3 mean = needle ? tex2Dlod(_Needle, float4(uv, 0, 12)).rgb : tex2Dlod(_Broad, float4(uv, 0, 12)).rgb;          // far off the wood takes on the map's colour, which is also what orbit shows
            c.rgb *= lerp(1, i.wood.rgb / max(mean, .02), _Map.z * smoothstep(_Map.x, _Map.y, away));
            c.rgb *= needle ? float3(.90, .87, .92) : float3(.89, .88, .89);        // measured against single trees, lab/compare.py
            float2 s = (n.rg * 2 - 1) * .6; o.Normal = normalize(float3(s, sqrt(saturate(1 - dot(s, s))) + .15)); float deep = saturate(1 - (c.a - i.crown.w) * 1.2);
            o.Albedo = c.rgb * lerp(.72, 1.06, deep); o.Occlusion = lerp(.65, 1, n.b * deep); o.Smoothness = 0; o.Specular = 0;        // none, as Parallax's trees: the usual 4 % of a blue sky is more than dark needles have of their own, and turned the woods teal
            o.Alpha = 1;
        }
        ENDCG
    }
}
