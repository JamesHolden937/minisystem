// Contact shadows and bounce light from what is on the screen. See Light.cs. Colours: KSP works in gamma; light is added up in linear (lin, gam)
Shader "MiniSystem/Light"
{
    SubShader
    {
        Cull Off ZWrite Off ZTest Always
        CGINCLUDE
        #pragma target 5.0
        #include "UnityCG.cginc"
        Texture2D<float> _CameraDepthTexture; Texture2D _MSOwn, _MSNormal, _MSLit, _MSHalf, _MSBounce; Texture2D<float> _MSFar; SamplerState sampler_linear_clamp, sampler_point_clamp;
        samplerCUBE _MSProbe; float4x4 _ToView; float4 _Ray, _Size; float2 _Z; float3 _SunView, legacyAmbientColor; float _Frame, _Shade, _Reach, _Thick, _Power, _Occlude, deferredAmbientBrightness, deferredAmbientTint;
        struct V { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; };
        V vert(uint i : SV_VertexID) { V o; float2 n = float2(i == 1 ? 3 : -1, i == 2 ? 3 : -1); o.pos = float4(n, .5, 1); o.uv = float2(n.x * .5 + .5, .5 - n.y * .5); return o; }
        float3 lin(float3 c) { return pow(max(c, 0), 2.2); } float3 gam(float3 c) { return pow(max(c, 0), 1 / 2.2); }
        float metres(float d) { return _Z.x / (d + _Z.y); }                                                             // distance along the view from the depth buffer
        float3 place(float2 uv, float z) { float2 n = uv * 2 - 1; return float3((n * _Ray.xy + _Ray.zw) * z, -z); }     // seen from the camera, which looks along -z
        float2 onScreen(float3 p) { return ((p.xy / -p.z - _Ray.zw) / _Ray.xy) * .5 + .5; }
        float noise(float2 p) { p += 5.588238 * fmod(_Frame, 64); return frac(52.9829189 * frac(dot(p, float2(.06711056, .00583715)))); }
        float3 normalAt(uint2 p) { return normalize(mul((float3x3)_ToView, _MSNormal[p].xyz * 2 - 1)); }
        ENDCG
        Pass                    // 0: contact shadows, multiplied into the Sun's shadows
        {
            Blend DstColor Zero
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            float4 frag(V i) : SV_Target
            {
                uint2 px = i.pos.xy; float d = _CameraDepthTexture[px]; if (d <= 0) return 1; float z = metres(d); float3 n = normalAt(px); float facing = dot(n, _SunView); if (facing <= 0) return 1;
                float3 p = place(i.uv, z) + n * z * .0012; float reach = z * _Reach, lit = 1; const int N = 14; float j = noise(px);
                for (int k = 0; k < N; k++)
                {
                    float t = (k + j) / N; t *= t; float3 q = p + _SunView * reach * t; if (q.z > -.05) break; float2 uv = onScreen(q); if (any(uv != saturate(uv))) break;
                    float s = _CameraDepthTexture.SampleLevel(sampler_point_clamp, uv, 0); if (s <= 0) continue; float behind = -q.z - metres(s);
                    if (behind > z * .0006 && behind < z * _Thick + .02) { lit = smoothstep(.6, 1, t); break; }
                }
                return lerp(1, lit, _Shade * saturate(facing * 8));
            }
            ENDCG
        }
        Pass                    // 1: the lit picture at half size, linear
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            float4 frag(V i) : SV_Target { uint2 p = uint2(i.pos.xy) * 2; return _CameraDepthTexture[p] > 0 ? float4(min(lin(_MSLit[p].rgb), 4), 1) : 0; }
            ENDCG
        }
        Pass                    // 2: its distances
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            float frag(V i) : SV_Target { float d = _CameraDepthTexture[uint2(i.pos.xy) * 2]; return d > 0 ? metres(d) : 1e9; }
            ENDCG
        }
        Pass                    // 3: bounce. Which part of the sky over a surface is covered by what, as 32 marks a slice (visibility bitmask, Therrien 2023); rgb: light that comes from there, a: share covered
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            float4 frag(V i) : SV_Target
            {
                uint2 px = i.pos.xy; float z = _MSFar[px]; if (z > 1e8) return 0; float2 at = (px * 2 + .5) * _Size.zw; float3 p = place(at, z), v = normalize(-p), n = normalAt(px * 2); p += n * z * .001;
                const int SLICES = 2, STEPS = 8; float a = noise(px), b = noise(px.yx + 31.7); float4 sum = 0;
                for (int s = 0; s < SLICES; s++)
                {
                    float phi = (s + a) * UNITY_PI / SLICES; float2 dir = float2(cos(phi), sin(phi)); float3 along = float3(dir, 0), flat_ = along - v * dot(along, v), axis = normalize(cross(flat_, v)); float3 inSlice = n - axis * dot(n, axis); float len = length(inSlice);
                    float bend = sign(dot(flat_, inSlice)) * acos(clamp(dot(inSlice, v) / max(len, 1e-4), -1, 1)); uint marks = 0;
                    for (int side = -1; side <= 1; side += 2) for (int k = 0; k < STEPS; k++)
                    {
                        float t = (k + b) / STEPS; t = t * t * t; float2 uv = at + side * dir * float2(_Size.y / _Size.x, 1) * (.35 * t + 2.5 * _Size.w); if (any(uv != saturate(uv))) break;
                        float far = _MSFar.SampleLevel(sampler_point_clamp, uv, 0); if (far > 1e8) continue; float3 q = place(uv, far), to = q - p, back = to - v * (.03 * far + .1); float r = length(to); to /= r;
                        float2 edge = side * -float2(acos(clamp(dot(to, v), -1, 1)), acos(clamp(dot(normalize(back), v), -1, 1))); edge = saturate((-edge - bend + UNITY_HALF_PI) / UNITY_PI); edge = side > 0 ? edge.xy : edge.yx; if (edge.x > edge.y) edge = edge.yx;
                        uint from = min(31u, (uint)(edge.x * 32)), count = (uint)ceil((edge.y - edge.x) * 32); uint m = count >= 32 ? 0xffffffffu : ((1u << count) - 1u) << from; uint fresh = countbits(m & ~marks); marks |= m;
                        if (fresh == 0) continue; float up = dot(n, to); if (up <= 0) continue; float3 there = normalAt(uint2(uv * _Size.xy)); float seen = smoothstep(-.05, .15, -dot(there, to));
                        float w = fresh / 32.0 * UNITY_PI * up * sqrt(saturate(1 - dot(to, v) * dot(to, v))) * seen; sum += w * float4(_MSHalf.SampleLevel(sampler_linear_clamp, uv, 4 * t).rgb, 1);
                    }
                }
                sum /= SLICES; return sum / max(1, sum.a);
            }
            ENDCG
        }
        CGINCLUDE
        float4 smooth(uint2 px, int2 step)
        {
            float z = _MSFar[px]; float3 n = normalAt(px * 2); float4 sum = 0; float all = 1e-5; if (z > 1e8) return 0; int2 most = int2(_Size.xy / 2) - 1;
            for (int k = -4; k <= 4; k++) { int2 q = clamp(int2(px) + k * step, 0, most); float w = exp(-k * k * .1) * exp(-abs(_MSFar[q] - z) / (z * .02)) * pow(saturate(dot(n, normalAt(q * 2))), 8); sum += w * _MSBounce[q]; all += w; }
            return sum / all;
        }
        ENDCG
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            float4 frag(V i) : SV_Target { return smooth(i.pos.xy, int2(1, 0)); }
            ENDCG }             // 4, 5: smoothed along surfaces
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            float4 frag(V i) : SV_Target { return smooth(i.pos.xy, int2(0, 1)); }
            ENDCG }
        Pass                    // 6: covered sky light out (as Deferred put it in), bounced light in. _Show: 1 only the bounce, 2 only the cover
        {
            ColorMask RGB
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            int _Show;
            float4 frag(V i) : SV_Target
            {
                uint2 px = i.pos.xy; float d = _CameraDepthTexture[px]; if (d <= 0) discard; float z = metres(d); float2 h = i.uv * _Size.xy / 2 - .5; int2 c = floor(h); float2 f = h - c; float4 b = 0; float all = 1e-5; int2 most = int2(_Size.xy / 2) - 1;
                for (int k = 0; k < 4; k++) { int2 o = int2(k & 1, k >> 1), q = clamp(c + o, 0, most); float w = lerp(1 - f.x, f.x, o.x) * lerp(1 - f.y, f.y, o.y) * exp(-abs(_MSFar[q] - z) / (z * .01)) + 1e-6; b += w * _MSBounce[q]; all += w; } b /= all;
                float4 own = _MSOwn[px]; float3 nw = normalize(_MSNormal[px].xyz * 2 - 1), sky = deferredAmbientBrightness * texCUBElod(_MSProbe, float4(nw, 4.33)).rgb; sky = lerp(length(sky), sky, deferredAmbientTint);
                sky = lerp(legacyAmbientColor, sky, saturate((length(sky) - length(legacyAmbientColor)) * 100)); float3 was = _MSLit[px].rgb, now = max(was - own.rgb * sky * max(0, own.a - (1 - b.a)) * _Occlude, 0);
                if (_Show == 1) return float4(gam(b.rgb), 1); if (_Show == 2) return 1 - b.a; return float4(gam(lin(now) + lin(own.rgb) * b.rgb * _Power), 1);
            }
            ENDCG
        }
    }
}
