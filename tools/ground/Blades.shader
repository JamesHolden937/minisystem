// Parallax's grass for the test: its own models, blades in the ground's colour, darker at the foot; the flat pictures cut out. _Foot < 1: our own thick grass, uv.y = 0 at the foot, uv.x = which blade
Shader "Lab/Blades"
{
    Properties { _MainTex("", 2D) = "white" {} _Color("", Color) = (1,1,1,1) _Cut("", Float) = -1 _Foot("", Float) = 1 }
    SubShader
    {
        Tags { "RenderType" = "TransparentCutout" "Queue" = "AlphaTest" } Cull Off
        CGPROGRAM
        #pragma surface surf Standard vertex:vert addshadow nolightmap
        #pragma multi_compile_instancing
        #pragma target 4.0
        sampler2D _MainTex; float4 _Color; float _Cut, _Foot; struct Input { float2 uv_MainTex; float3 col; }; UNITY_INSTANCING_BUFFER_START(P) UNITY_DEFINE_INSTANCED_PROP(float4, _Ground) UNITY_INSTANCING_BUFFER_END(P)
        void vert(inout appdata_full v, out Input o) { UNITY_INITIALIZE_OUTPUT(Input, o); o.col = UNITY_ACCESS_INSTANCED_PROP(P, _Ground).rgb; v.normal = normalize(v.normal * .3 + float3(0, 1, 0)); }
        void surf(Input i, inout SurfaceOutputStandard o) { float4 c = tex2D(_MainTex, i.uv_MainTex); clip(c.a - _Cut); o.Albedo = saturate(c.rgb * _Color.rgb * i.col * lerp(_Foot, 1, i.uv_MainTex.y) * lerp(1, .90 + .20 * frac(i.uv_MainTex.x * float3(7, 5, 11)), _Foot < 1)); o.Smoothness = 0; }
        ENDCG
    }
}
