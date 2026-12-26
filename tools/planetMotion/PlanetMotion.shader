// Motion of everything that stands on the planet, for DLSS, TAA, FSR and XeSS: uv now - uv a frame ago, drawn over Unity's wherever something solid was drawn that is not inside a craft's box. See PlanetMotion.cs
Shader "MiniSystem/PlanetMotion"
{
    SubShader
    {
        Cull Off ZWrite Off ZTest Always
        CGINCLUDE
        #pragma target 4.0
        #include "UnityCG.cginc"
        sampler2D_float _CameraDepthTexture; float4x4 _ClipToView, _ViewToClip, _ViewToOldClip, _ViewToCraft[8]; int _Crafts;
        struct V { float4 pos : SV_POSITION; float2 ndc : TEXCOORD0; };
        V vert(uint i : SV_VertexID) { V o; o.ndc = float2(i == 1 ? 3 : -1, i == 2 ? 3 : -1); o.pos = float4(o.ndc, .5, 1); return o; }       // one triangle over the screen; ndc as on the target, where Unity draws the scene upside down (_ProjectionParams.x = -1)
        float4 place(float2 ndc)                                 // where the pixel is, seen from the camera; sky and craft drop out
        {
            float depth = tex2Dlod(_CameraDepthTexture, float4(ndc.x * .5 + .5, .5 - ndc.y * .5, 0, 0)).r; clip(depth > 0 ? 1 : -1); float4 v = mul(_ClipToView, float4(ndc.x, ndc.y * _ProjectionParams.x, depth, 1)); v /= v.w;
            for (int k = 0; k < _Crafts; k++) { float3 b = abs(mul(_ViewToCraft[k], v).xyz); clip(max(b.x, max(b.y, b.z)) - 1); }
            return v;
        }
        ENDCG
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            float2 frag(V i) : SV_Target { float4 v = place(i.ndc), a = mul(_ViewToClip, v), b = mul(_ViewToOldClip, v); return (a.xy / a.w - b.xy / b.w) * float2(.5, -.5 * _ProjectionParams.x); }
            ENDCG
        }
        Pass                    // test only (PlanetMotion.Debug_): paints the pixels pass 0 covers
        {
            Blend SrcAlpha OneMinusSrcAlpha
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            float4 frag(V i) : SV_Target { place(i.ndc); return float4(1, 0, 1, .5); }
            ENDCG
        }
    }
}
