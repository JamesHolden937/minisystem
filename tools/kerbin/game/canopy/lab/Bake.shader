Shader "Lab/Bake"          // seen from above: colour, and in alpha the height as a share of the highest top
{
    Properties { _MainTex("", 2D) = "white" {} _Color("", Color) = (1,1,1,1) _Cutoff("", Float) = .5 _Top("", Float) = 1 }
    SubShader { Cull Off Pass {
        CGPROGRAM
        #pragma vertex v
        #pragma fragment f
        #pragma multi_compile_instancing
        #include "UnityCG.cginc"
        sampler2D _MainTex; float4 _Color; float _Cutoff, _Top; struct O { float4 p : SV_POSITION; float2 uv : TEXCOORD0; float y : TEXCOORD1; };
        O v(appdata_full i) { UNITY_SETUP_INSTANCE_ID(i); O o; o.p = UnityObjectToClipPos(i.vertex); o.uv = i.texcoord; o.y = mul(unity_ObjectToWorld, i.vertex).y; return o; }
        float4 f(O i) : SV_Target { float4 c = tex2D(_MainTex, i.uv); clip(c.a - _Cutoff); return float4(saturate(c.rgb * _Color.rgb), saturate(i.y / _Top)); }
        ENDCG } }
}
