// The shadow a body casts on its own night side, multiplied into the Sun's screen-space shadow mask. KSP's shadow maps end a few km from the camera; past that every slope that faces
// the Sun is lit, however far below the horizon the Sun is, and glitters as the camera moves.
Shader "MiniSystem/NightShadow"
{
    SubShader
    {
        Pass
        {
            ZTest Always ZWrite Off Cull Off Blend DstColor Zero
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 4.0
            #include "UnityCG.cginc"
            Texture2D _CameraDepthTexture;
            float4 _Body;       // centre in world space, radius of the ground that makes the horizon
            float4 _Sun;        // direction to it, half width of dusk (sine)
            float4x4 _ToWorld;  // clip space to world, of the camera being drawn
            float4 vert(float4 v : POSITION) : SV_POSITION { return float4(v.xy, 0.5, 1); }
            float4 frag(float4 pos : SV_POSITION) : SV_Target
            {
                float depth = _CameraDepthTexture.Load(int3(pos.xy, 0)).r;
                if (depth == 0) return 1;                                                   // sky (reversed z)
                float4 p = mul(_ToWorld, float4(pos.xy / _ScreenParams.xy * 2 - 1, depth, 1));
                float3 v = p.xyz / p.w - _Body.xyz; float r = length(v), dip = sqrt(saturate(1 - _Body.w * _Body.w / (r * r)));      // high ground sees the Sun after it has set below
                return smoothstep(-_Sun.w, _Sun.w, dot(v, _Sun.xyz) / r + dip);
            }
            ENDCG
        }
    }
}
