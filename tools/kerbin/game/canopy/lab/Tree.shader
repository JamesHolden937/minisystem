// Parallax's trees for the offline test: plain light, its cut-out and its turning flat pictures (ParallaxScatterUtils.cginc: Billboard)
Shader "Lab/Tree"
{
    Properties { _MainTex("", 2D) = "white" {} _Color("", Color) = (1,1,1,1) _Cutoff("", Float) = .5 _Turn("", Float) = 0 _BumpMap("", 2D) = "bump" {} }
    SubShader
    {
        Tags { "RenderType" = "TransparentCutout" "Queue" = "AlphaTest" } Cull Off
        CGPROGRAM
        #pragma surface surf Standard vertex:vert addshadow nolightmap
        #pragma multi_compile_instancing
        #pragma target 4.0
        sampler2D _MainTex, _BumpMap; float4 _Color; float _Cutoff, _Turn; struct Input { float2 uv_MainTex; };
        void vert(inout appdata_full v)
        {
            // as Parallax: turned by the camera's axis, not towards its place; 1 = BILLBOARD_USE_MESH_NORMALS, 2 = BILLBOARD
            if (_Turn > 0) { float3 f = normalize(mul((float3x3)unity_WorldToObject, UNITY_MATRIX_V[2].xyz)), r = normalize(cross(f, float3(0, 1, 0))); v.vertex.xyz = v.vertex.x * r + v.vertex.y * float3(0, 1, 0) + v.vertex.z * f; if (_Turn > 1) { v.normal = normalize(float3(f.x, 0, f.z)); v.tangent.xyz = r; } }
            v.tangent.w = -v.tangent.w;       // its binormal is cross(tangent, normal), Unity's the other way round
        }
        void surf(Input i, inout SurfaceOutputStandard o) { float4 c = tex2D(_MainTex, i.uv_MainTex); clip(c.a - _Cutoff); o.Albedo = saturate(c.rgb * _Color.rgb); o.Smoothness = 0; float4 b = tex2D(_BumpMap, i.uv_MainTex); float2 n = float2(b.r * b.a, b.g) * 2 - 1; o.Normal = float3(n, sqrt(saturate(1 - dot(n, n)))); }
        ENDCG
    }
}
