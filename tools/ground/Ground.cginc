// Ground made of sums. LIVE: every pixel worked out in the frame. Otherwise make.cpp's pictures for what is smaller than some 2 m, live noise for all above. p in m, y up; w = width of a pixel on the ground, m:
// whatever is finer than two pixels fades out, or it would flicker.
float3 _RockC, _MeadowC;          // mean colours
struct G { float3 c; float3 g; float h, s, sky; };          // colour, slope of the height (world), height m, smoothness, open sky
uint H1(uint3 q) { uint h = q.x * 1597334673u ^ q.y * 3812015801u ^ q.z * 2798796415u; h ^= h >> 15; h *= 2246822519u; h ^= h >> 13; h *= 3266489917u; return h ^ (h >> 16); }
float4 R4(uint h) { return float4(h & 255u, h >> 8 & 255u, h >> 16 & 255u, h >> 24) / 255.; }
float3 Dir(int3 q) { return R4(H1((uint3)(q + 32768))).xyz * 2 - 1; }
#define FADE(size) saturate(2 - 4 * w / (size))
// gradient noise, about -1..1: slope, value
float4 N3(float3 x)
{
    int3 i = (int3)floor(x); float3 f = x - i, u = f * f * f * (f * (f * 6 - 15) + 10), d = 30 * f * f * (f * (f - 2) + 1);
    float3 a = Dir(i), b = Dir(i + int3(1,0,0)), c = Dir(i + int3(0,1,0)), e = Dir(i + int3(1,1,0)), k = Dir(i + int3(0,0,1)), l = Dir(i + int3(1,0,1)), m = Dir(i + int3(0,1,1)), n = Dir(i + 1);
    float A = dot(a, f), B = dot(b, f - float3(1,0,0)), C = dot(c, f - float3(0,1,0)), E = dot(e, f - float3(1,1,0)), K = dot(k, f - float3(0,0,1)), L = dot(l, f - float3(1,0,1)), M = dot(m, f - float3(0,1,1)), N = dot(n, f - 1);
    float3 g = lerp(lerp(lerp(a, b, u.x), lerp(c, e, u.x), u.y), lerp(lerp(k, l, u.x), lerp(m, n, u.x), u.y), u.z)
        + d * float3(lerp(lerp(B - A, E - C, u.y), lerp(L - K, N - M, u.y), u.z), lerp(lerp(C - A, E - B, u.x), lerp(M - K, N - L, u.x), u.z), lerp(lerp(K - A, L - B, u.x), lerp(M - C, N - E, u.x), u.y));
    return float4(g, lerp(lerp(lerp(A, B, u.x), lerp(C, E, u.x), u.y), lerp(lerp(K, L, u.x), lerp(M, N, u.x), u.y), u.z)) * 1.4;
}
float3 N2(float2 x, int s)
{
    int2 i = (int2)floor(x); float2 f = x - i, u = f * f * f * (f * (f * 6 - 15) + 10), d = 30 * f * f * (f * (f - 2) + 1);
    float2 a = Dir(int3(i, s)).xy, b = Dir(int3(i + int2(1,0), s)).xy, c = Dir(int3(i + int2(0,1), s)).xy, e = Dir(int3(i + 1, s)).xy; float A = dot(a, f), B = dot(b, f - float2(1,0)), C = dot(c, f - float2(0,1)), E = dot(e, f - 1);
    return float3(lerp(lerp(a, b, u.x), lerp(c, e, u.x), u.y) + d * float2(lerp(B - A, E - C, u.y), lerp(C - A, E - B, u.x)), lerp(lerp(A, B, u.x), lerp(C, E, u.x), u.y)) * 1.5;
}
// ---- large, live in both kinds: patches 4 to 200 m wide. x: lush or dry, y: bare or thick, z: rock, warm or cold
float3 Patches(float3 p, float w)
{
    float a = N2(p.xz / 170, 1).z, b = N2(p.xz / 47, 2).z, c = N2(p.xz / 13, 3).z, d = N2(p.xz / 4.1, 4).z * FADE(4.1);
    return float3(.55 * a + .35 * b + .25 * c + .15 * d, .3 * b + .5 * c + .45 * d, .7 * a - .5 * b + .3 * c);
}
// beds of the cliffs, 1 to 5 m thick, hard ones stand out and are paler: slope, height; both kinds
float4 Beds(float3 p, float w, out float tone)
{
    float n = N3(p / float3(70, 40, 70) + 3).w, m = N3(p / float3(11, 8, 11) + 5).w; float4 r = 0; tone = 0; float size = 4.6; for (int k = 0; k < 2; k++)
    {
        float t = p.y / size + (k ? 5 : 1.6) * n + .22 * m, i = floor(t), f = t - i, e = .14, f0 = FADE(size * .5); float4 a = R4(H1(uint3(int3(i, 5 + k, 0) + 32768))), b = R4(H1(uint3(int3(i - 1, 5 + k, 0) + 32768))); float s = saturate(f / e), d = (a.x - b.x) * size * .22;
        r.w += f0 * (b.x * size * .22 + d * s * s * (3 - 2 * s)); r.y += f0 * clamp(d * 6 * s * (1 - s) / (e * size), -1.3, 1.3); tone += f0 * lerp(b.x + b.y, a.x + a.y, s) * .5 - f0 * .5; size = 1.3;
    }
    return r;
}
// ---- live
float4 Faces(float3 x, float3 size, float tilt, uint s, out float tone)          // the highest of the planes in the eight nearest cells, which sink before they leave the eight: slope, height
{
    int3 i = (int3)floor(x - .5); float4 r = float4(0, 0, 0, -99); tone = 0;
    for (int k = 0; k < 8; k++)
    {
        int3 c = i + int3(k & 1, k >> 1 & 1, k >> 2); uint h = H1((uint3)(c + 32768) + s); float4 a = R4(h), b = R4(h * 2654435769u ^ h >> 7); float3 d = (x - c - .25 - .5 * a.xyz) * size, g = (b.xyz - float3(.5, .62, .5)) * 2 * tilt; float m = size.y;
        float3 e = saturate((abs(x - c - .5) - .45) / .55); float v = (a.w - .5) * .5 * tilt * m + dot(g, d) - .9 * tilt * dot(d * d, 1 / size) - tilt * m * 1.5 * dot(e * e / (1.0001 - e), 1); if (v > r.w) { r = float4(g - 1.8 * tilt * d / size, v); tone = b.w - .5; }
    }
    return r;
}
G LiveRock(float3 p, float w)
{
    G o; float4 h = 0; float tone = 0, t; float4 a = N3(p / 1.1), b = N3(p / .31 + 9); float3 q = p + .09 * a.www * float3(1, .7, -1) + .03 * float3(b.w, -b.w, b.w); float worn = smoothstep(-.35, .45, N3(p / 1.7 + 31).w);
    #define FACE(X, Y, T, A, S, V) { float f = FADE(Y); [branch] if (f > 0) { h += A * f * Faces(q / float3(X, Y, X), float3(X, Y, X), T, S, t); tone += V * f * t; } }
    h = Beds(p, w, t); tone = .4 * t; FACE(9, 5.5, .30, 1, 17u, .08) float big = h.w; FACE(1.35, .8, .5, 1, 27u, .10) FACE(.5, .3, .55, lerp(1, .6, worn), 37u, .10) FACE(.19, .11, .42, lerp(1, .22, worn), 47u, .06) FACE(.07, .045, .34, lerp(1, .22, worn), 57u, .06)
    // beds and cracks
    float bed = q.y / .45 + .5 * a.w, fr = frac(bed), on = saturate(1.6 * N3(float3(p.x / 1.3, floor(bed) * .37, p.z / 1.3)).w) * FADE(.45); h += on * float4(0, -.05 / .45, 0, -.05 * fr); h.w += .05 * on * smoothstep(0, .06, fr); h.y += .05 * on * (fr < .06 ? 1 / .027 : 0) * FADE(.027);
    float4 v = N3(q / float3(1.5, .9, 1.5) + 50); float cw = .012, open = smoothstep(.0, .4, N3(p / .9 + 70).w) * FADE(.02), cr = open * (1 - smoothstep(0, cw, abs(v.w))); h.w -= .03 * cr; h.xyz += .03 * open * (abs(v.w) < cw) * sign(v.w) * v.xyz * float3(.67, 1.1, .67) / cw * .5;
    // grain
    float gr = 0, amp = 1; float3 gs = 0; float l = .083; for (int k = 0; k < 4; k++) { float f = FADE(l); [branch] if (f > 0) { float4 n = N3(p / l + k * 17); gr += f * amp * n.w; gs += f * amp / l * n.xyz; } amp *= .6; l *= .5; } h += .0028 * float4(gs, gr);
    // colour
    float4 st = N3(p / 2.1 + 90), s2 = N3(p / .45 + 95); float pit = smoothstep(.35, .75, N3(p / .035 + 120).w) * FADE(.035);
    float3 c = lerp(float3(.44, .42, .385), float3(.365, .36, .355), smoothstep(-.4, .4, st.w + .4 * s2.w)); c = lerp(c, float3(.45, .365, .285), .5 * smoothstep(.05, .8, st.x * .5 + .5 * s2.x)); c *= 1 + tone + .14 * gr - .13 * pit; c *= 1 - .5 * cr;
    float li = N3(p / .10 + 200).w, lf = N3(p / .021 + 210).w * FADE(.021), lic = smoothstep(.42, .52, li + .22 * lf) * FADE(.1); c = lerp(c, float3(.58, .60, .53) * (.9 + .2 * lf), .5 * lic); h.w += .001 * lic;
    o.c = c; o.g = h.xyz; o.h = h.w - 1; o.sky = saturate(.80 + 1.8 * (h.w - big)) * clamp(.95 + .05 * big, .75, 1) * (1 - .6 * cr); o.s = .22 - .1 * lic; return o;
}
G LiveMeadow(float3 p, float w)
{
    G o; float2 x = p.xz, g = 0; float f = 0, h, amp = 1, l = .4, hs = 0; for (int k = 0; k < 6; k++) { float a = FADE(l); [branch] if (a > 0) { float3 n = N2(x / l, 10 + k); f += a * amp * n.z; g += a * amp / l * n.xy; } amp *= .55; l *= .5; }
    float3 c = lerp(float3(.17, .125, .085), float3(.25, .19, .13), saturate(.5 + .6 * f)); g *= .014; h = .014 * f; float what = 0;
    // crumbs: one ball a cell, two sizes
    for (int m = 0; m < 2; m++) { float s = m ? .009 : .021, a = FADE(s); [branch] if (a > 0) { int2 i = (int2)floor(x / s - .5); for (int k = 0; k < 4; k++) { int2 e = i + int2(k & 1, k >> 1); float4 r = R4(H1(uint3(e + 32768, 30 + m))); float2 d = x - (e + .25 + .5 * r.xy) * s; float R = s * (.12 + .33 * r.z * r.z), t = dot(d, d) / (R * R);
        if (t < 1) { float z = sqrt(1 - t), y = .014 * f + R * .7 * (z - .35); if (y > h) { h = lerp(h, y, a); g = lerp(g, -d / (R * max(z, .25)) * .7, a); c = lerp(c, lerp(float3(.16, .115, .075), float3(.30, .23, .16), r.w) * (.8 + .35 * z), a); } } } } }
    // stems: ten layers of ribbons, each in a direction of its own, one ribbon a cell, bent by a slow noise
    float a = FADE(.012); float3 wv = N2(x / .5, 40), dens = N2(x / .5 + 7, 41);
    [branch] if (a > 0) for (int n = 0; n < 10; n++)
    {
        float t = n * 2.399 + 1.1 * wv.z, L = .10 + .05 * frac(n * .618), W = .0125, cs, sn; sincos(n * 2.399, sn, cs); float2 y = float2(cs * x.x + sn * x.y, -sn * x.x + cs * x.y) + .02 * wv.z; int i = (int)floor(y.x / L + frac(n * .37)); y.x -= (i - frac(n * .37)) * L; y.y += .010 * sin(y.x * 21 + n + i * 5); int j = (int)floor(y.y / W);
        for (int k = 0; k < 2; k++)
        {
            int J = j + (k ? (frac(y.y / W) > .5 ? 1 : -1) : 0); float4 r = R4(H1(uint3(int2(i, J) + 32768, 50 + n))); if (r.x * 1.35 - .35 > .24 + .5 * dens.z) continue; float sl = (r.y - .5) * .16, cy = (J + .3 + .4 * r.z) * W + (y.x - .5 * L) * sl, hw = .0007 + .0013 * r.w, e = (y.y - cy) / hw, u = y.x / L; 
            if (abs(e) < 1 && u > .04 && u < .96) { float z = .0035 + .0012 * n + .007 * 4 * u * (1 - u) * r.y + .7 * hw * (1 - e * e) + .014 * f; if (z > h) { h = lerp(h, z, a); float2 q = -.7 * 2 * e * float2(-sn, cs); g = lerp(g, q, a); bool green = r.x < .03; what = green ? 1 : .5; c = lerp(c, (green ? float3(.24, .30, .11) : lerp(float3(.52, .43, .27), float3(.31, .25, .17), frac(r.z * 7))) * (1 - .15 * abs(e)), a); } }
        }
    }
    o.sky = saturate(.42 + h * 20); c *= (.45 + .75 * o.sky); o.c = lerp(_MeadowC, c, a); o.g = float3(g.x, 0, g.y); o.h = h; o.sky = lerp(.6, o.sky, a); o.s = .08 + .14 * what; return o;
}
// ---- pictures. A picture laid out in hexagons, each piece from another place of it (Mikkelsen 2022): nothing repeats. turn = 1: pieces turned too
sampler2D _RockA, _RockB, _MeadowA, _MeadowB; float4 _RockM, _MeadowM;          // M: width, height
struct T { float4 a, b; };
void Hex(float2 x, float size, out float3 k, out int2 v0, out int2 v1, out int2 v2) { float2 s = mul(float2x2(1, 0, -.57735027, 1.15470054), x / size); int2 b = (int2)floor(s); float3 t = float3(frac(s), 0); t.z = 1 - t.x - t.y; float g = step(0, -t.z), h = 2 * g - 1; k = float3(-t.z * h, g - t.y * h, g - t.x * h); v0 = b + (int)g; v1 = b + int2(g, 1 - g); v2 = b + int2(1 - g, g); }
void One(sampler2D A, sampler2D B, float2 x, float2 dx, float2 dy, int2 v, float turn, float size, float W, out float4 a, out float4 b)
{
    float4 r = R4(H1(uint3(v + 32768, 77))); float cs, sn; sincos(turn * r.z * 6.2831853, sn, cs); float2x2 m = float2x2(cs, -sn, sn, cs); float2 mid = mul(v, float2x2(1, 0, .5, .8660254)) * size; float2 uv = mul(m, x - mid) / W + r.xy; dx = mul(m, dx) / W; dy = mul(m, dy) / W; a = tex2Dgrad(A, uv, dx, dy); b = tex2Dgrad(B, uv, dx, dy); b.xy = mul(b.xy * 4 - 2, m);
}
T Pic(sampler2D A, sampler2D B, float2 x, float2 dx, float2 dy, float turn, float W)
{
    float3 k; int2 v[3]; float size = W * .55; Hex(x, size, k, v[0], v[1], v[2]); float4 a0 = 0, a1 = 0, a2 = 0, b0 = 0, b1 = 0, b2 = 0; k = saturate((k - .12) / .64);
    [branch] if (k.x > 0) One(A, B, x, dx, dy, v[0], turn, size, W, a0, b0); [branch] if (k.y > 0) One(A, B, x, dx, dy, v[1], turn, size, W, a1, b1); [branch] if (k.z > 0) One(A, B, x, dx, dy, v[2], turn, size, W, a2, b2);
    float3 h = k + .35 * float3(a0.w, a1.w, a2.w) * (k > 0); float top = max(h.x, max(h.y, h.z)) - .16; k *= max(h - top, 0); k /= dot(k, 1); T t; t.a = a0 * k.x + a1 * k.y + a2 * k.z; t.b = b0 * k.x + b1 * k.y + b2 * k.z; return t;          // the higher piece covers the lower
}
void RockAt(float3 p, float3 n, float3 dx, float3 dy, float W, inout float3 g, inout float4 a, inout float2 b)          // two of three sides; pieces not turned: beds stay level
{
    float2 k = pow(abs(n.xz), 6); float up = pow(abs(n.y), 6) * .5; float3 q = float3(k.x, up, k.y); q = saturate(q / (q.x + q.y + q.z) - .15); q /= dot(q, 1); T t; a = 0; b = 0; g = 0;
    [branch] if (q.x > 0) { t = Pic(_RockA, _RockB, p.zy, dx.zy, dy.zy, 0, W); a += q.x * t.a; b += q.x * t.b.zw; g += q.x * float3(0, t.b.y, t.b.x); }
    [branch] if (q.y > 0) { t = Pic(_RockA, _RockB, p.xz, dx.xz, dy.xz, 1, W); a += q.y * t.a; b += q.y * t.b.zw; g += q.y * float3(t.b.x, 0, t.b.y); }
    [branch] if (q.z > 0) { t = Pic(_RockA, _RockB, p.xy, dx.xy, dy.xy, 0, W); a += q.z * t.a; b += q.z * t.b.zw; g += q.z * float3(t.b.xy, 0); }
}
G PicRock(float3 p, float3 n, float3 dx, float3 dy)
{
    G o; float3 g, g2; float4 a, a2; float2 b, b2; RockAt(p, n, dx, dy, _RockM.x, g, a, b); RockAt(p.zyx * float3(1, 1, -1) + 137, n.zyx * float3(1, 1, -1), dx.zyx * float3(1, 1, -1), dy.zyx * float3(1, 1, -1), _RockM.x * 11, g2, a2, b2); g2 = g2.zyx * float3(-1, 1, 1);          // the same rock again 11 times as large
    o.c = _RockC * a.rgb * 2 * lerp(1, a2.rgb * 2, .2); float t, w = max(length(dx), length(dy)); float4 be = Beds(p, w, t); o.c *= 1 + .4 * t;
    // e: broken or worn smooth
    float e = smoothstep(-.45, .55, N3(p / float3(13, 7, 13) + 60).w + .5 * N3(p / float3(3.1, 2, 3.1) + 65).w); o.c = lerp(dot(o.c, .333) * .5 + _RockC * .5, o.c, .45 + .55 * e); o.g = g * lerp(.4, 1.15, e) + g2 * lerp(.15, .8, e) + be.xyz; o.h = (a.w - .5) * _RockM.y + (a2.w - .5) * _RockM.y * 3 + be.w - .5; o.s = b.x; o.sky = lerp(1, b.y * (.8 + .2 * b2.y), .5 + .5 * e); return o;
}
G PicMeadow(float3 p, float3 dx, float3 dy) { G o; T t = Pic(_MeadowA, _MeadowB, p.xz, dx.xz, dy.xz, 1, _MeadowM.x); o.c = _MeadowC * t.a.rgb * 2; o.g = float3(t.b.x, 0, t.b.y); o.h = (t.a.w - .4) * _MeadowM.y; o.s = t.b.z; o.sky = t.b.w; return o; }
