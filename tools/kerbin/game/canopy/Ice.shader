// Sea ice: thin layers just over the water (KerbinIce.cs), cut down to the floes, each as high as it stands out of the sea. No pictures: every floe is worked out from its place, so it is the same one from any
// distance and on any quad. Three sizes, some 3 km, 800 m and 200 m, each filling what the larger ones leave open. What is smaller than a pixel turns into its share of the sea, spread over the pixels.
Shader "MiniSystem/Ice"
{
    Properties { _Tint("Snow", Vector) = (.61, .64, .68, 0) _Thin("Young ice", Vector) = (.21, .285, .33, 0) }
    SubShader
    {
        Tags { "RenderType" = "TransparentCutout" "Queue" = "Geometry+11" }
        Stencil { Ref 32 Comp Always Pass Replace }      // as Canopy.shader
        CGPROGRAM
        #pragma surface surf StandardSpecular vertex:vert exclude_path:prepass noforwardadd nolightmap nodynlightmap nodirlightmap nometa
        #pragma target 5.0
        float4 _Tint, _Thin;
        // place: metres from a corner that is a multiple of 32768 m; corner: that corner / 32768; sea: share under ice, size of floes, fast to the coast; high: metres of this layer over the sea
        struct Input { float4 place; float4 sea; float4 corner; float3 worldPos; float4 screenPos; };
        void vert(inout appdata_full v, out Input o) { UNITY_INITIALIZE_OUTPUT(Input, o); o.place = v.texcoord; o.corner = v.texcoord1; o.sea = v.texcoord2; }
        uint3 mixed(uint3 v) { v = v * 1664525u + 1013904223u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; v ^= v >> 16; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; return v; }       // pcg3d
        float3 rnd(int2 c, uint s) { return (mixed(uint3((uint2)(c + 1048576), s)) & 0xffffffu) / 16777216.0; }
        // smooth noise, -1..1, with its slope (per metre) in yz. cells: how many fit into 32768 m
        float3 swell(float2 p, int2 k, int cells, uint s)
        {
            float w = 32768.0 / cells; float2 q = p / w; int2 i = (int2)floor(q); float2 f = q - i, u = f * f * (3 - 2 * f), d = 6 * f * (1 - f) / w; i += k * cells;
            float a = rnd(i, s).x, b = rnd(i + int2(1, 0), s).x, c = rnd(i + int2(0, 1), s).x, e = rnd(i + int2(1, 1), s).x; return float3(lerp(lerp(a, b, u.x), lerp(c, e, u.x), u.y) * 2 - 1, 2 * d * float2(lerp(b - a, e - c, u.y), lerp(c - a, e - b, u.x)));
        }
        // the floe at p: x = metres to its edge, y = 0..1 its own number, zw = way to its middle
        float4 floe(float2 p, int2 k, int cells, uint s)
        {
            float w = 32768.0 / cells; float2 q = p / w; int2 i = (int2)floor(q); float a = 9, b = 9, id = 0; float2 A = 0, B = 0;
            for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { int2 c = i + int2(x, y); float3 r = rnd(c + k * cells, s); float2 d = c + .5 + (r.xy - .5) * .85 - q; float l = dot(d, d); if (l < a) { b = a; B = A; a = l; A = d; id = r.z; } else if (l < b) { b = l; B = d; } }
            return float4(dot((A + B) * .5, normalize(B - A)) * w, id, A * w);
        }
        void surf(Input i, inout SurfaceOutputStandardSpecular o)
        {
            float2 p = i.place.xy; int2 k = (int2)round(i.corner.xy); float high = i.place.z, share = i.sea.x, size = i.sea.y, fast = i.sea.z, foot = sqrt(length(ddx(p)) * length(ddy(p)));
            float2 px = floor(i.screenPos.xy / i.screenPos.w * _ScreenParams.xy); float grain = frac(52.9829189 * frac(dot(px, float2(.06711056, .00583715)))); clip(share - .003);
            // ragged edges
            float3 w1 = swell(p, k, 64, 11), w2 = swell(p, k, 256, 12), w3 = foot < 60 ? swell(p, k, 1024, 13) : 0, w4 = foot < 15 ? swell(p, k, 4096, 14) : 0, w5 = foot < 4 ? swell(p, k, 16384, 15) : 0;
            float2 q = p + float2(w1.x, w2.x) * float2(90, 40) + w3.xx * float2(9, -9) + w4.xx * float2(2.5, 2.5);
            // big, middle, small: how many of them there are, and how wide the water between them
            float3 many = saturate(float3(smoothstep(.35, .95, share) * (.25 + .75 * size), share * (.65 + .35 * size) + .05, share * 1.15)), cut = lerp(float3(.13, .10, .09), float3(.004, .006, .010), smoothstep(.45, 1, share)); float left = 1, cover = 0, up = 0, young = 0, tone = 0, seam = 0, inside = 0; float3 cells = float3(10, 40, 160);
            [unroll] for (int n = 0; n < 3; n++)
            {
                float w = 32768 / cells[n], gap = cut[n] * w + (n == 0 ? 2 : 1.2), mean = many[n] * saturate(1 - 4 * gap / w), b = mean, id = .5, d = w * .25;
                if (foot < w * .5) { float4 f = floe(q, k, (int)cells[n], 21 + n); d = min(f.x, w * lerp(.44, .85, smoothstep(.3, .9, share)) - length(f.zw)) - gap * (.3 + 1.6 * frac(f.y * 91.3)); id = f.y / max(many[n], .001); float here = id < 1 ? saturate(d / max(foot, .01) + .5) : 0; b = lerp(here, mean, smoothstep(.12, .5, foot / w)); id = frac(f.y * 37.7); }
                float take = left * b; cover += take; up += take * (n == 0 ? .7 + .7 * id : n == 1 ? .5 + .6 * id : .25 + .5 * id); young += take * saturate((id - .72) * 5) * (1 - size) * (n > 0); seam = max(seam, saturate(1 - max(d, 0) / (n == 0 ? 22 : 11)) * (n < 2) * step(.35, frac(id * 5.7)) * step(.5, take)); tone += take * frac(id * 13.1); inside += take * saturate(d / (n == 0 ? 60 : 25)); left -= take;
            }
            // leads: cracks many kilometres long that open right across the plates, tens of metres wide, and end somewhere
            float3 l1 = swell(p + w1.xx * 160 + w2.xx * 45, k, 5, 16), l2 = swell(p + w1.xx * float2(-190, 130) + w2.xx * 40, k, 9, 17); float2 far = float2(abs(l1.x), abs(l2.x)) / max(float2(length(l1.yz), length(l2.yz)), 2e-5);
            float2 wide = float2(18 + 190 * saturate(l2.x * 1.3 - .15), 10 + 90 * saturate(l1.x * 1.3 - .2)) * smoothstep(-.6, .1, float2(l2.x, -l1.x)); float2 cr = saturate((wide - far) / max(foot, 1) + .5) * saturate(wide / max(foot, 1)) * smoothstep(.5, .85, share); float crack = max(cr.x, cr.y) * (1 - fast);
            cover *= 1 - crack; up *= 1 - crack; young *= 1 - crack; inside *= 1 - crack; tone *= 1 - crack; left = 1 - cover;
            // open leads in deep cold skin over with young ice, dark and flat
            float skin = left * lerp(saturate((share - .93 + .16 * w1.x + .10 * w2.x) * 300), smoothstep(.80, .97, share), smoothstep(100, 400, foot)); float s = max(fast, 0); cover = lerp(cover, 1, s); up = lerp(up / max(cover, .01), .8, s); young = lerp(young, 0, s); inside = lerp(inside / max(cover, .01), 1, s);
            tone = lerp(tone / max(cover, .01), .6, s); float all = cover + skin; all = all > .97 ? 1.01 : all; bool ice = cover > grain * min(all, .99); clip(all - grain - .001);
            // pressure ridges where plates were pushed together: long narrow walls up to 3 m
            float r = foot < 40 ? seam * smoothstep(.6, .95, share) * (1 - fast) * saturate(.5 + w3.x) * (1 - crack) + pow(saturate(1 - abs(w2.x * .6 + w1.x * .5) * 9), 3) * (.3 + .7 * share) : 0, height = ice ? up * lerp(.55, 1, inside) + 2.2 * r * (.4 + .6 * abs(w4.x)) + .12 * w4.x + .06 * w5.x : .05; clip(height - high);
            float2 slope = ice ? w3.yz * 1.1 + w4.yz * .55 + w5.yz * .16 + r * (w3.yz * 7 + w4.yz * 2) : w4.yz * .05; slope *= smoothstep(120, 10, foot); o.Normal = normalize(float3(-slope, 1));
            float3 c = lerp(_Tint.rgb * (1 + .07 * w1.x + .05 * w2.x + .05 * w3.x + .03 * w4.x) * (1 + (tone - .6) * lerp(.28, .15, share)), _Thin.rgb * 1.45, ice ? saturate(young / max(cover, .01)) * .8 : 0); c = lerp(c, float3(.62, .76, .82), r * .25); if (!ice) c = _Thin.rgb * (1 + .12 * w2.x);
            c = lerp(c, float3(.42, .60, .66), ice ? saturate(1 - (height - high) * 6) * saturate(1 - high * 2) * step(foot, 3) * .5 * (1 - inside) : 0);       // wet foot of the edge
            o.Albedo = saturate(c); o.Occlusion = 1; o.Smoothness = ice ? .12 : .45; o.Specular = ice ? .02 : .03; o.Alpha = 1;
        }
        ENDCG
    }
}
