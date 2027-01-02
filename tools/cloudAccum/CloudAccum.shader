// Our accumulation of the sparse cloud rays, in place of pass 0 of Scatterer-EVE/ReconstructRaymarchedClouds (same inputs and outputs; EVE renders and binds them).
// Each frame one ray in a block of about 4 x 3 pixels is new. Scatterer takes the cloud's motion and the limits on history once per block, so both jump at block edges and flying draws stair steps there.
// Here both are weighted sums of the rays round the pixel itself, with weights that fall to nothing at the window's edge: they change smoothly from pixel to pixel.
Shader "Hidden/MiniSystem/CloudAccum"
{
    SubShader
    {
        Pass
        {
            Cull Off ZWrite Off ZTest Always
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 4.0
            #include "UnityCG.cginc"

            Texture2D<float> cameraDepthBufferForClouds;
            Texture2D newRaysBuffer, newRaysBufferBilinear, historyBuffer;
            Texture2D<float2> newRaysMotionVectors, historyMotionVectors;
            Texture2D<float> newRaysWeightedDepth, historyDistance, upscalingHeuristics;
            SamplerState sampler_PointClamp, sampler_LinearClamp;
            float3 sphereCenter; float innerSphereRadius, outerSphereRadius;
            float2 reprojectionUVOffset, reconstructedTextureResolution, invReconstructedTextureResolution, paddedReconstructedTextureResolution, invNewRaysRenderResolution;
            float useCombinedOpenGLDistanceBuffer, continuousAccumulationDistance;
            float4x4 CameraToWorld, GPUCameraToWorld, currentVP;
            float _AccumBlend, _AccumGamma, _AccumSpread;

            struct V { float2 uv : TEXCOORD0; float4 pos : SV_POSITION; };
            V vert(float4 v : POSITION)
            {
                V o; o.uv = float2(v.x, v.y * _ProjectionParams.x) + .5; o.pos = float4(v.xy * 2, 0, 1); return o;
            }

            // how far along the ray the cloud layer starts; -2: it is never met
            float entry(float3 dir)
            {
                float3 to = sphereCenter - _WorldSpaceCameraPos; float along = dot(dir, to), all = dot(to, to), off = all - along * along;
                float inFar = -1, outNear = -1, outFar = -1;
                float h = innerSphereRadius * innerSphereRadius - off;
                if (h >= 0) { float a = along >= 0 ? along + sqrt(h) : along - sqrt(h); inFar = max(a, (all - innerSphereRadius * innerSphereRadius) / a); }
                h = outerSphereRadius * outerSphereRadius - off;
                if (h >= 0) { float a = along >= 0 ? along + sqrt(h) : along - sqrt(h), b = (all - outerSphereRadius * outerSphereRadius) / a; outNear = min(a, b); outFar = max(a, b); }
                if (outFar < 0 && inFar < 0) return -2;
                float height = length(to);
                return height > outerSphereRadius ? outNear : height > innerSphereRadius ? 0 : inFar;
            }

            // metres to the ground or craft behind the pixel
            float sceneDistance(float2 uv, float depth)
            {
                if (useCombinedOpenGLDistanceBuffer > .5) return depth * 750000;
                float4 p = mul(unity_CameraInvProjection, float4(uv * 2 - 1, 1, 1));
                float4 dir = float4(mul((float3x3)GPUCameraToWorld, float3(p.xy, -p.z)), 0), eye = float4(_WorldSpaceCameraPos, 1);
                float t = (dot(currentVP[2], eye) - depth * dot(currentVP[3], eye)) / (depth * dot(currentVP[3], dir) - dot(currentVP[2], dir));
                return length(dir.xyz * t);
            }

            float4 catmullRom(float2 uv)
            {
                float2 p = uv * reconstructedTextureResolution, c = floor(p - .5) + .5, f = p - c;
                float2 w0 = f * (-.5 + f * (1 - .5 * f)), w1 = 1 + f * f * (-2.5 + 1.5 * f), w2 = f * (.5 + f * (2 - 1.5 * f)), w3 = f * f * (-.5 + .5 * f), w12 = w1 + w2;
                float2 a = (c - 1) * invReconstructedTextureResolution, m = (c + w2 / w12) * invReconstructedTextureResolution, b = (c + 2) * invReconstructedTextureResolution;
                float4 sum = 0; float all = 0, w;
                #define TAP(x, y, k) w = k; sum += w * historyBuffer.SampleLevel(sampler_LinearClamp, float2(x, y), 0); all += w;
                TAP(m.x, a.y, w12.x * w0.y) TAP(a.x, m.y, w0.x * w12.y) TAP(m.x, m.y, w12.x * w12.y) TAP(b.x, m.y, w3.x * w12.y) TAP(m.x, b.y, w12.x * w3.y)
                return sum / all;
            }

            struct O { float4 colour : SV_Target0; float2 motion : SV_Target1; float distance : SV_Target2; float stable : SV_Target3; };

            O frag(V i)
            {
                O o; float2 uv = i.uv, ruv = float2(uv.x, _ProjectionParams.x > 0 ? 1 - uv.y : uv.y);
                float4 view = mul(unity_CameraInvProjection, float4(uv * 2 - 1, 1, 1)), world = mul(CameraToWorld, view);
                float start = entry(normalize(world.xyz / world.w - _WorldSpaceCameraPos));
                float depth = cameraDepthBufferForClouds.SampleLevel(sampler_PointClamp, ruv, 0);
                if (start == -2 || (depth > 0 && start >= sceneDistance(ruv, depth))) { o.colour = float4(0, 0, 0, 1); o.motion = -65504; o.distance = -1; o.stable = 255; return o; }

                // q: this pixel in the rays' grid, where ray k was shot at (k + .5) blocks + the frame's offset
                float2 inPadded = ruv * reconstructedTextureResolution / paddedReconstructedTextureResolution;
                float2 q = (inPadded - reprojectionUVOffset) / invNewRaysRenderResolution - .5, q0 = floor(q);
                uint w0, h0; newRaysBuffer.GetDimensions(w0, h0); int2 last = int2(w0, h0) - 1;
                float2 clampTo = reconstructedTextureResolution - .5;

                float4 mean = 0, square = 0, soft = 0, meanAll = 0, squareAll = 0; float2 motion = 0; float sum = 0, sumAll = 0, softSum = 0, motionSum = 0, far = 0, nearest = 1e9;
                float4 ray = 0; float2 rayMotion = 0; float rayDistance = 0, rayPixels = 1e9; bool rayMoves = false;
                float depthRef = max(depth, 1e-15);
                for (int y = -1; y <= 2; y++)
                    for (int x = -1; x <= 2; x++)
                    {
                        float2 k = q0 + float2(x, y), e = k - q; int3 at = int3(clamp(int2(k), 0, last), 0);
                        float near = dot(e, e); float w = saturate(1 - near / 4); w = w * w * w; float ws = saturate(1 - near / (_AccumSpread * _AccumSpread)); ws *= ws;
                        if (w <= 0 && ws <= 0) continue;
                        float4 c = newRaysBuffer.Load(at); float2 mv = newRaysMotionVectors.Load(at); float d = newRaysWeightedDepth.Load(at);
                        bool moves = mv.x > -98 && mv.y > -98;
                        if (!moves || c.a > .99999) c = float4(0, 0, 0, 1);
                        float2 shot = ((k + .5) * invNewRaysRenderResolution + reprojectionUVOffset) * paddedReconstructedTextureResolution;      // in pixels
                        float there = cameraDepthBufferForClouds.SampleLevel(sampler_PointClamp, min(shot, clampTo) * invReconstructedTextureResolution, 0);
                        float same = abs(max(there, 1e-15) - depthRef) / depthRef < .1 ? 1 : 0;
                        meanAll += w * c; squareAll += w * c * c; sumAll += w; w *= same;
                        mean += w * c; square += w * c * c; sum += w; soft += ws * c; softSum += ws;
                        if (moves) { float m = (w + 1e-4 * ws) * (1.02 - c.a); motion += m * mv; far += m * d; motionSum += m; nearest = min(nearest, d); }
                        float2 px = shot - ruv * reconstructedTextureResolution; float p2 = dot(px, px);
                        if (p2 < rayPixels) { rayPixels = p2; ray = c; rayMotion = mv; rayDistance = d; rayMoves = moves; }
                    }
                if (sum < 1e-4) { mean = meanAll; square = squareAll; sum = sumAll; }
                mean /= sum; square /= sum; soft = softSum > 0 ? soft / softSum : mean;
                bool moving = motionSum > 0; if (moving) { motion /= motionSum; far /= motionSum; }
                bool fresh = rayPixels < .25;
                float4 wide = _AccumGamma * sqrt(max(square - mean * mean, 0));

                float2 before = uv - (moving ? motion : 0);
                float2 hm = historyMotionVectors.SampleLevel(sampler_PointClamp, before, 0);
                bool seen = moving && all(before >= 0) && all(before <= 1) && hm.x > -99 && hm.y > -99;
                o.motion = fresh && rayMoves ? rayMotion : moving ? motion : -65504;
                o.stable = 0;
                if (!seen)
                {
                    o.colour = fresh ? lerp(soft, ray, .5) : soft; o.distance = moving ? (fresh && rayMoves ? rayDistance : far) : -1;
                    return o;
                }

                float4 was = catmullRom(before), held = clamp(was, mean - wide, mean + wide);
                float wasFar = historyDistance.SampleLevel(sampler_LinearClamp, before, 0);
                float count = upscalingHeuristics.SampleLevel(sampler_LinearClamp, before, 0) * 255;
                float moved = saturate(length(hm - motion) * 500);
                bool changed = abs(far - wasFar) > .1 * far;
                // far cloud that stays put: let history stand as it is, which takes out the rays' noise (as Scatterer does)
                if (!changed && nearest * 100 > continuousAccumulationDistance)
                {
                    o.stable = min(count + 1, 255) / 255;
                    if (count > 5) held = lerp(held, was, .9 * (1 - moved) * (1 - saturate((abs(far - wasFar) / max(far, 1e-6) - .01) / .04)));
                }
                if (changed) held = lerp(held, soft, .5 * moved);
                // a new ray counts where it was shot and a little round it
                float take = _AccumBlend * exp(-rayPixels / 1.5) * (1 - .5 * moved);
                o.colour = lerp(held, ray, take);
                o.distance = fresh && rayMoves ? rayDistance : lerp(wasFar, far, changed ? moved : .15);
                if (any(o.colour != o.colour)) o.colour = float4(0, 0, 0, 1);
                return o;
            }
            ENDCG
        }
    }
}
