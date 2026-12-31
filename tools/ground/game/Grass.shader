// Our thick grass: tufts of bent blades (MiniSystemGround.cs) where Tiles.compute sowed them. Drawn without a mesh: DrawMeshInstancedIndirect took 9 ms for what takes 0.9 this way. uv: which blade, height along it
Shader "MiniSystem/Grass"
{
    Properties { _Foot("", Float) = .24 _Sky("", Float) = 0 }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry+5" } Cull Off
        CGINCLUDE
        #pragma target 5.0
        #pragma only_renderers d3d11 glcore
        #include "UnityCG.cginc"
        #include "UnityPBSLighting.cginc"
        #include "Common.cginc"
        StructuredBuffer<Tile> _Tiles; float _Foot, _Sky;
        struct A { float3 v, n; float2 u; }; StructuredBuffer<A> _Blades;
        struct I { float4 pos : SV_POSITION; float3 n : NORMAL; float3 c : COLOR; };
        void Put(uint id, uint tile, out float3 p, out float3 n, out float3 c)
        {
            A v = _Blades[id]; Tile t = _Tiles[tile]; float cs, sn; sincos(t.turn, sn, cs); float3 y = t.n, x = normalize(cross(y, _GrZ.xyz)), z = cross(x, y); float3 q = float3(cs * v.v.x - sn * v.v.z, v.v.y * t.h, sn * v.v.x + cs * v.v.z), m = float3(cs * v.n.x - sn * v.n.z, v.n.y, sn * v.n.x + cs * v.n.z);
            p = t.p + x * q.x + y * q.y + z * q.z; n = normalize((x * m.x + y * m.y + z * m.z) * .5 + y); c = saturate(t.c * lerp(_Foot, 1, v.u.y) * (.90 + .20 * frac(v.u.x * float3(7, 5, 11) + t.seed)));
        }
        ENDCG
        Pass
        {
            Tags { "LightMode" = "Deferred" } Stencil { Ref 32 Comp Always Pass Replace }
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ UNITY_HDR_ON
            I vert(uint id : SV_VertexID, uint tile : SV_InstanceID) { I o; float3 p; Put(id, tile, p, o.n, o.c); o.pos = mul(UNITY_MATRIX_VP, float4(p, 1)); return o; }
            void frag(I i, out half4 g0 : SV_Target0, out half4 g1 : SV_Target1, out half4 g2 : SV_Target2, out half4 g3 : SV_Target3)
            {
                UnityStandardData u; u.diffuseColor = i.c; u.occlusion = 1; u.specularColor = 0; u.smoothness = 0; u.normalWorld = normalize(i.n); UnityStandardDataToGbuffer(u, g0, g1, g2); g3 = half4(_Sky * u.diffuseColor * max(0, ShadeSH9(half4(u.normalWorld, 1))), 1);
                #ifndef UNITY_HDR_ON
                g3.rgb = exp2(-g3.rgb);
                #endif
            }
            ENDCG
        }
        Pass
        {
            Tags { "LightMode" = "ShadowCaster" }
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            float4 vert(uint id : SV_VertexID, uint tile : SV_InstanceID) : SV_POSITION { float3 p, n, c; Put(id, tile, p, n, c); return UnityApplyLinearShadowBias(mul(UNITY_MATRIX_VP, float4(p, 1))); }
            float4 frag() : SV_Target { return 0; }
            ENDCG
        }
    }
}
