// Cloud maps out of the simulated weather, for EVE's volumetric clouds. The costly part, the pattern of the clouds, is drawn in slices, a set every second or so. From the last two sets, slid along the wind to this
// moment, the maps themselves are made every frame, for the piece of sky in view: there mountains hold their clouds and valleys their mist while the air moves on. The maps are in EVE's cloud frame (u = 1/2 + atan2(x, z) / 2 pi, v = acos(y) / pi).
// Clouds are cloud photographs cut into patches some 160 km wide. A patch keeps its shape and is carried by the wind at its middle, for four hours, then has faded into the next one: nothing is stretched, nothing jumps.
// Which part of a patch is cloud follows from the weather there: its pixels are ranked, a cover of 30 % shows the top 30 %.
Shader "MiniSystem/Weather"
{
    Properties { _Tiles ("", 2DArray) = "" {} }
    CGINCLUDE
    #pragma target 5.0
    #pragma vertex vert
    #include "UnityCG.cginc"
    #define R 1500e3
    UNITY_DECLARE_TEX2DARRAY(_Tiles);
    sampler2D _Air0, _Wind0, _Air1, _Wind1;                // two steps of the simulation
    sampler2D _Air, _Wind;                                 // the weather at the moment a set is for: low cloud (rank: 0 the clearest place, 1 the cloudiest), towers, rain (below 0: snow), mist | wind east, north, humidity, high cloud
    sampler2D _LowA, _TowersA, _AirA, _WindA, _LowB, _TowersB, _AirB, _WindB; float4 _TurnA[3], _TurnB[3];      // the last two sets: patterns, weather, and the cloud frame they were drawn in
    sampler2D _Ground, _Src, _Src2;
    float4 _Size;                                          // the map: 1 / width, 1 / height, m a texel at the equator
    float4 _Step;                                          // s since the first step, s to the second, share of the second
    struct Patch { float3 at; float life; float4 h, h2; float mood; }; struct Tower { float3 at; float life, there, size; float2 dir; float4 h; };      // where the wind has carried them by now (Tracks in Weather.cs)
    StructuredBuffer<Patch> _Patches; StructuredBuffer<Tower> _Towers; StructuredBuffer<uint2> _PatchCells, _TowerCells; StructuredBuffer<uint> _PatchList, _TowerList;      // cells of latitude and longitude: first entry, count
    float4 _Slide;                                         // s since the older set, s until the newer, share of the newer; from afar: how white, less than 1 or EVE draws every thick cloud plain white
    float4 _Turn[3];                                       // cloud frame -> geographic (x: lat 0 lon 0, y: north pole, z: lat 0 lon 90)
    float4 _Look;                                          // cover, softness, mountains, height
    float4 _Sky;                                           // fair weather: how much scattered cloud in place of an empty sky; contrast of the pattern there; how much the simulation, not the pattern, draws storms (0 to 1); how much clouds gather in groups 50 to 150 km wide
    float _Mood;                                           // how much whole patches differ in cover, some hundred km wide: groups in fair weather, lanes in cloudy belts
    float _Shield;                                         // most cover of the thin high cloud that spreads from storms and fronts: it shows the shape of a whole storm
    float4 _Shape;                                         // most cover of anvils, columns and low clouds: below 1, or EVE's noise has nothing to carve and they are smooth blobs; half width of a column in units of its tower's size

    float4 vert(uint i : SV_VertexID) : SV_Position { return float4(i == 1 ? 3 : -1, i == 2 ? 3 : -1, .5, 1); }

    float3 place(float4 pos)                               // geographic unit vector of a texel
    {
        float2 uv = pos.xy * _Size.xy; float s, c, st, ct; sincos((uv.x - .5) * 6.28318531, s, c); sincos(uv.y * 3.14159265, st, ct); float3 d = float3(s * st, ct, c * st);
        return float3(dot(_Turn[0].xyz, d), dot(_Turn[1].xyz, d), dot(_Turn[2].xyz, d));
    }
    float2 uvOf(float3 g) { return float2(atan2(g.z, g.x) * .159154943 + .5, acos(clamp(g.y, -1, 1)) * .318309886); }
    void compass(float3 g, out float3 east, out float3 north) { float c = max(sqrt(g.x * g.x + g.z * g.z), 1e-4); east = float3(-g.z, 0, g.x) / c; north = float3(-g.y * g.x / c, c, -g.y * g.z / c); }
    float3 drift(float3 g, float2 metres) { float3 e, n; compass(g, e, n); return normalize(g + (e * metres.x + n * metres.y) / R); }
    uint3 pcg(uint3 v) { v = v * 1664525u + 1013904223u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; v ^= v >> 16; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; return v; }
    float4 dice(int i, int j, float n) { uint3 a = pcg(uint3(i + 40000, j + 40000, (uint)n)); uint3 b = pcg(a); return float4(a >> 8, b.x >> 8) / 16777216.; }
    float4 air(float3 g) { return tex2Dlod(_Air, float4(uvOf(g), 0, 0)); }
    float4 wind(float3 g) { return tex2Dlod(_Wind, float4(uvOf(g), 0, 0)); }
    float ramp(float x, float a, float b) { return smoothstep(a, b, x); }

    // ---- the weather at one moment: both steps slide along the wind and meet -----------------------------------------------------------------------------------------------
    struct Two { float4 a : SV_Target0; float4 b : SV_Target1; };
    Two now(float4 pos : SV_Position)
    {
        float2 uv = pos.xy * _Size.xy; float s, c, st, ct; sincos((uv.x - .5) * 6.28318531, s, c); sincos(uv.y * 3.14159265, st, ct); float3 g = float3(c * st, ct, s * st);        // this one is geographic
        float2 u = lerp(tex2Dlod(_Wind0, float4(uv, 0, 0)).xy, tex2Dlod(_Wind1, float4(uv, 0, 0)).xy, _Step.z); float4 a = float4(uvOf(drift(g, -u * _Step.x)), 0, 0), b = float4(uvOf(drift(g, u * _Step.y)), 0, 0);
        Two o; o.a = lerp(tex2Dlod(_Air0, a), tex2Dlod(_Air1, b), _Step.z); o.b = lerp(tex2Dlod(_Wind0, a), tex2Dlod(_Wind1, b), _Step.z); o.b.xy = u; return o;
    }

    // ---- patches of cloud --------------------------------------------------------------------------------------------------------------------------------------------------------
    static const float SIZE[9] = { 85e3, 85e3, 600e3, 25e3 * 2, 120e3, 120e3, 150e3, 400e3, 37.5e3 * 2 };
    #define CELL 160e3
    uint2 cell(StructuredBuffer<uint2> t, float3 g, int w) { const float2 uv = uvOf(g); return t[min((int)(uv.y * w / 2), w / 2 - 1) * w + min((int)(frac(uv.x) * w), w - 1)]; }
    float2 tile(int n, float2 m, float4 h, float blur = 0) { float s, c; sincos(h.x * 6.2831853, s, c); float2 t = float2(c * m.x - s * m.y, s * m.x + c * m.y) / SIZE[n] + h.yz; return UNITY_SAMPLE_TEX2DARRAY_LOD(_Tiles, float3(t, n), max(blur, log2(_Size.z * 1024 / SIZE[n]))).xy; }

    // rank (0..1) and height of the cloud pattern at g
    float2 pattern(float3 g)
    {
        float2 sum = 0, ground = 0; float sq = 0, mood = 0; const uint2 list = cell(_PatchCells, g, 128);
        for (uint i = 0; i < list.y; i++)
        {
            const Patch c = _Patches[_PatchList[list.x + i]]; const float3 off = g - c.at; const float w0 = saturate(1 - dot(off, off) * (R * R / CELL / CELL / 1.4)); if (w0 <= 0) continue;
            float3 e, no; compass(c.at, e, no); const float2 q = float2(dot(off, e), dot(off, no)) * R; const float4 h = c.h, h2 = c.h2, a = air(c.at); const float deck = ramp(a.x - a.y * .8, .5, .85);
            float2 v = 0; if (deck > .01) v += deck * (tile((int)(h2.y * 3.999), q, h) - float2(.5, 0)); if (deck < .99) v += (1 - deck) * (tile(4 + (int)(h2.z * 4.999), q, h2.zwxy) - float2(.5, 0)); v.x *= 6 / sqrt(deck * deck + (1 - deck) * (1 - deck));
            const float loose = lerp(.3, 1, 1 - ramp(a.x, .4, .75)), wide = _Sky.w * lerp(.5, 1, loose);        // groups of our own only in fair weather: in storms and fronts they would hide the shape that the simulation gives
            v.x = sqrt(1 - wide * wide) * v.x + wide * lerp(6, 8.4, loose) * (tile(2, q * .83, h2.wxyz, 4.5 * loose).x - .5);        // a wide pattern over it, so that the small tiles do not show their repeats. In fair weather blurred to 13 km and as much stronger: heaps gather in clusters 20 to 70 km wide, as in the painted maps
            const float w = w0 * w0 * w0 * c.life; sum += w * v; ground += w; sq += w * w; mood += w * c.mood * loose * (1 - ramp(abs(a.z), .1, .8));
        }
        const float z = (sum.x / sqrt(max(sq, 1e-8)) + _Mood * mood / max(ground.x, 1e-5)) / sqrt(1 + _Mood * _Mood); return float2(1 / (1 + exp(-1.7 * z)), sum.y / max(ground.x, 1e-5));        // sum of normal numbers, divided so that it is one again, and its rank
    }

    // cover that hills add (upwind) or take (downwind). What is as wide as the simulation's cells is in the simulation already
    float hills(float3 g, float4 w)
    {
        const float s = length(w.xy) + .1; const float2 up = -w.xy / s * 9e3; float4 a = float4(uvOf(g), 0, 0), b = float4(uvOf(drift(g, up)), 0, 0); float rise = tex2Dlod(_Ground, a).x - tex2Dlod(_Ground, b).x; a.w = 4; b.w = 4; rise -= tex2Dlod(_Ground, a).x - tex2Dlod(_Ground, b).x;
        const float x = rise / 1100 * min(s / 7, 1.3) * _Look.z; return clamp(x > 0 ? x * ramp(w.z, .3, .75) : x, -.5, .5);
    }
    // ---- towers: each its own, 2 hours from first to last. x: how much tower is here, y: how near its middle
    float2 towers(float3 g)
    {
        float2 best = 0; const uint2 list = cell(_TowerCells, g, 512);
        for (uint i = 0; i < list.y; i++)
        {
            // ragged, and drawn out downwind as an anvil is; the raggedness belongs to the tower and moves with it
            const Tower c = _Towers[_TowerList[list.x + i]]; const float3 o = g - c.at; const float rad = c.size; if (dot(o, o) * R * R > 9 * rad * rad) continue;
            float3 e, no; compass(c.at, e, no); float2 q = float2(dot(o, e), dot(o, no)) * R; const float4 h2 = c.h.yzwx; q += (float2(tile(6, q, h2).x, tile(6, q, h2.yzwx).x) - .5) * 1.5 * rad; const float bump = (tile(4, q * 1.7, h2).x - .5) * 4.5 + (tile(6, q * 3.1, h2.zwxy).x - .5) * 4.5;
            float2 a = float2(dot(q, c.dir), dot(q, float2(-c.dir.y, c.dir.x))) / rad; if (a.x > 0) a.x *= .6; const float d2 = dot(a, a);
            const float x = c.there * c.life * exp(-1.5 * d2) * max(0, 1 + .42 * bump); if (x > best.x) best = float2(x, c.life * exp(-.693 * dot(q, q) / (rad * rad * _Shape.w * _Shape.w)) * max(0, 1 + .12 * bump));
        }
        return best;
    }

    // ---- this moment, from the last two sets ---------------------------------------------------------------------------------------------------------------------------------------------
    struct Here { float4 air, wind; float2 pattern, tower; float mist; };
    float2 back(float3 g, float4 t[3]) { const float3 d = g.x * t[0].xyz + g.y * t[1].xyz + g.z * t[2].xyz; return float2(.5 + atan2(d.x, d.z) * .159154943, acos(clamp(d.y, -1, 1)) * .318309886); }
    Here here(float3 g)
    {
        const float4 q = float4(uvOf(g), 0, 0); const float x = _Slide.z; const float2 u = lerp(tex2Dlod(_WindA, q).xy, tex2Dlod(_WindB, q).xy, x); const float3 a = drift(g, -u * _Slide.x), b = drift(g, u * _Slide.y); const float4 qa = float4(uvOf(a), 0, 0), qb = float4(uvOf(b), 0, 0), ma = float4(back(a, _TurnA), 0, 0), mb = float4(back(b, _TurnB), 0, 0);
        Here h; h.air = lerp(tex2Dlod(_AirA, qa), tex2Dlod(_AirB, qb), x); h.wind = lerp(tex2Dlod(_WindA, qa), tex2Dlod(_WindB, qb), x); h.wind.xy = u; h.pattern = lerp(tex2Dlod(_LowA, ma).xy, tex2Dlod(_LowB, mb).xy, x); h.tower = lerp(tex2Dlod(_TowersA, ma).xy, tex2Dlod(_TowersB, mb).xy, x); h.mist = lerp(tex2Dlod(_AirA, q).w, tex2Dlod(_AirB, q).w, x); return h;
    }
    // how tall the pattern's clouds are, mean over some 4 texels: the kind map is not filtered, and neighbours of very different height are cliffs along its squares. Cover, which is filtered, and EVE's noise keep the detail
    float tall(float3 g)
    {
        const float4 q = float4(uvOf(g), 0, 0); const float2 u = lerp(tex2Dlod(_WindA, q).xy, tex2Dlod(_WindB, q).xy, _Slide.z); const float2 a = back(drift(g, -u * _Slide.x), _TurnA), b = back(drift(g, u * _Slide.y), _TurnB); const float2 k = _Size.xy * 1.5; float s = 0;
        for (int i = -1; i <= 1; i += 2) for (int j = -1; j <= 1; j += 2) { const float2 o = float2(i, j) * k; s += lerp(tex2Dlod(_LowA, float4(a + o, 0, 0)).y, tex2Dlod(_LowB, float4(b + o, 0, 0)).y, _Slide.z); } return s / 4;
    }
    // Cover has the tones of the painted maps (theirs and ours have the same): half the sky under .23, a tenth over .8, and those where the simulation has the middle of a storm or front. The simulation gives a rank; rank and pattern
    // are both turned into normal numbers, added so that the sum is one again, and read off the painted maps' own distribution. In thick cloud the simulation draws the shape. In fair weather the pattern does, with more contrast: small dense heaps and nothing between them, not an even haze
    float bell(float rank) { rank = clamp(rank, .012, .988); return log(rank / (1 - rank)) / 1.7; }
    // the pattern's heights are bunched in the middle: this draws out the tall end only, to about where the painted maps have it (towering cumulus: 97 and 99 % of cloud). The rest stays: EVE's low kinds are thin, and clouds
    // made lower here (tried: the painted maps' whole spread) let the Sun through and lost their shadows
    float lift(float s)
    {
        const float2 p[7] = { float2(0, 0), float2(.11, .11), float2(.2, .27), float2(.337, .48), float2(.443, .65), float2(.494, .74), float2(1, 1) };
        int i = 0; [unroll] for (int k = 1; k < 6; k++) if (s > p[k].x) i = k; return lerp(p[i].y, p[i + 1].y, saturate((s - p[i].x) / (p[i + 1].x - p[i].x)));
    }
    float2 low(float3 g, Here h)
    {
        float s = bell(h.air.x) + (_Look.x - 1) * 2 + 1.6 * hills(g, h.wind); s = s < -.35 ? -.35 + (s + .35) * (1 - _Sky.x * lerp(.5, 1, ramp(h.wind.z, -.2, .1))) : s;        // fair weather: scattered cloud, not an empty sky; empty where air sinks round a storm
        const float storm = ramp(s, -.3, .6), k = lerp(.5, _Sky.z, storm), much = lerp(_Sky.y, sqrt(1 - _Sky.z * _Sky.z), storm), z = (k * s + much * bell(h.pattern.x) - .27 * (1 - storm) * _Sky.y) * _Look.y, cov = 1 - exp(-.45 * pow(max(z + .75, 0), 1.7));
        return float2(cov * _Shape.z, lift(saturate(tall(g) * _Look.w + .3 * h.air.y * ramp(h.air.x, .3, .7))));
    }
    // EVE's kinds: 1 a column from the low clouds to the top, 1/2 an anvil only, 0 thin trails. So a column has to be wide itself, or an anvil stands on a stalk; solid inside. EVE's noise carves only where cover is between some .05 and .7: so the kind changes at the foot of the wall and cover climbs slowly behind it, over some km. Ripples in the map itself would be flutes from bottom to top. The anvil frays into trails
    float2 high(Here h)
    {
        const float2 t = h.tower; if (t.x < .02) return 0; const float n = h.pattern.x - .5, column = saturate((t.y + n * .3 * (1 - .5 * t.y) - .08) / .8), wall = ramp(column, .02, .3), anvil = ramp(t.x + n * .6 * (1 - column), .1, .8);
        return float2(lerp(anvil * _Shape.x * (.5 + .8 * h.pattern.x), lerp(.35, _Shape.y, column), wall), lerp(.5 * ramp(anvil, .15, .8), 1, wall));
    }
    // high cloud, a layer of its own: sheets that spread from storms and fronts on the wind up there. Drawn out into fibres along the wind, which only cirrus does. x: cover, y: how thick
    float2 cirrus(float3 g)
    {
        const Here h = here(g); if (h.wind.w < .03) return 0; const float2 along = h.wind.xy / (length(h.wind.xy) + .1); float n = 0; [unroll] for (int i = -3; i <= 3; i++) n += tex2Dlod(_LowB, float4(back(drift(g, 7e4 + along * i * 6e3), _TurnB), 0, 0)).x / 7;      // the pattern from elsewhere, or it would repeat the low clouds below
        const float x = saturate(h.wind.w * 1.5 + (n - .5) * 1.1 * ramp(h.wind.w, 0, .3) - .06); return float2(x * _Shield, x);
    }
    // ---- light, for the view from afar -------------------------------------------------------------------------------------------------------------------------------------------------------
    sampler2D _Tops; float4 _Sun; float4 _Light;           // how high the clouds reach, in units of 14 km; the Sun, geographic; shadow, relief, heights drawn so many times too high, veil
    float lowTop(float2 c) { return ramp(c.x, .1, .7) * (1750 + 1700 + 4000 * c.y); }
    float towerTop(float2 c) { return saturate(c.x / _Shape.x) * (6500 + 7000 * saturate(c.y)); }
    float top(float3 g, float lod) { return tex2Dlod(_Tops, float4(back(g, _Turn), 0, lod)).x * 14e3; }
    // how bright a cloud top at height z looks: in the shadow of higher clouds towards the Sun, and leaning to or from it
    float sunlit(float3 g, float z, float white)
    {
        const float up = dot(g, _Sun.xyz); if (up < -.15) return white * _Slide.w; float3 t = _Sun.xyz - g * up; const float flat = max(length(t), 1e-3); t /= flat; const float rise = max(up, .03) / flat;
        float dark = 0; [unroll] for (int i = 0; i < 6; i++) { const float d = 2500 * exp2(i * .75), y = z + d * rise / _Light.z + d * d / (2 * R); dark = max(dark, saturate((top(normalize(g + t * d / R), i * .5) - y) / (500 + .06 * d))); }
        float lean = 0; [unroll] for (int k = 0; k < 3; k++) { const float d = 3000 * exp2(k * 1.4); lean += clamp((top(normalize(g - t * d / R), k * 1.4) - top(normalize(g + t * d / R), k * 1.4)) / (2 * d) * _Light.z, -1, 1); }
        return white * (1 - _Light.x * dark) * clamp(1 - _Light.y * lean * flat, .35, 1.4) * _Slide.w;
    }
    // ---- each cloud at the height of its own place. EVE has one height for a layer; what stands where is read from a table by the cloud's kind. So the kind map holds a number for base, top and shape together, and the
    // table (pass "Table") has a column for each. Neighbouring numbers mean different clouds: there the kind map is not filtered. Layers: 0 low clouds, 1 towers, 2 rain, 5 high cloud
    // Towers and rain are filtered: their number runs along one quantity that changes evenly, and EVE reads between two columns. Unfiltered, every texel of a changing number stood as a block from foot to top (curtains with straight
    // edges). Towers: the number is the top of the storms at that place; all have one shape (TOWER) and the base at the camera (_One, hidden in the low clouds). Rain: the number is the base there; rain and thunder are one density, and
    // snow has a second row, run the other way round so that the two meet in one base and not across all of them
    #define TOWER .88       // between edge (an anvil only: at .75 mushrooms on stalks) and core (a column: at 1 flat-walled drums)
    sampler2D _Rise;                                       // base of the clouds, tops of storms, m above the sea, 512 x 256
    sampler2D _Curve, _Sums; float4 _Shell; float _Dense[12]; int _Layer; float4 _One;      // EVE's own table; its sums; the layer from, to (m), kinds, densest; density of each kind; base and top of towers and rain
    int3 counts(int l) { return l == 0 ? int3(32, 64, 8) : l == 1 ? int3(1, 256, 1) : l == 2 ? int3(64, 2, 1) : int3(1, 128, 32); }       // steps of base, top, shape: 16384 at most. Neighbours a step apart stand like a cliff, so many steps for what is seen
    float2 span(int l, float a, float b)                   // from the steps to m above the sea
    {
        const float low = l == 1 ? _One.x : 200 + a * (l == 0 ? 90 : 70), high = 5000 + b * (6500. / max(counts(l).y - 1, 1));
        return l == 0 ? float2(low, low + 5700) : l == 1 ? float2(low, max(high, low + 3000)) : l == 2 ? float2(-20, low + 400) : float2(high - 1450, high + 50);
    }
    float code(int l, float shape, float3 g)
    {
        const int3 n = counts(l); const float2 z = tex2Dlod(_Rise, float4(uvOf(g), 0, 0)).xy;
        if (l == 1) return (saturate((z.y - 5000) / 6500) * (n.y - 1) + .5) / n.y;       // not rounded, here and for rain: EVE reads between two columns
        if (l == 2) { const float at = clamp((z.x - 200) / 70, 0, n.x - 1); return ((shape > .75 ? n.x + at : n.x - 1 - at) + .5) / (n.x * n.y); }
        const float a = clamp(round((z.x - 200) / (l == 0 ? 90 : 70)), 0, n.x - 1), b = clamp(round((z.y - 5000) * ((n.y - 1) / 6500.)), 0, n.y - 1), s = round(saturate(shape) * (n.z - 1));
        // low clouds: base, shape (finer steps where most are: its square root), and the most significant digit is how fast the noise rolls here, by the wind. EVE's shader takes the kind's number as the share of the second of its two
        // noises (Weather.cs, Roll): the one rolling slowly or the one rolling fast
        if (l == 0)
        {
            const float4 q = float4(uvOf(g), 0, 0); const float v = round(ramp(length(lerp(tex2Dlod(_WindA, q).xy, tex2Dlod(_WindB, q).xy, _Slide.z)), 4, 11) * (n.z - 1));
            const float c = round(sqrt(saturate(shape * clamp(z.y / 11450, .7, 1))) * (n.y - 1));       // shallower in cold air
            return (a + n.x * (c + n.y * v) + .5) / (n.x * n.y * n.z);
        }
        return (a + n.x * (b + n.y * s) + .5) / (n.x * n.y * n.z);
    }
    float3 decode(int l, float x) { const int3 n = counts(l); const int k = min((int)(x * (n.x * n.y * n.z)), n.x * n.y * n.z - 1); if (l == 1) return float3(0, k, TOWER); if (l == 2) return k < n.x ? float3(n.x - 1 - k, 0, .375) : float3(k - n.x, 0, 1); if (l == 0) { const float c = (float)((k / n.x) % n.y) / (n.y - 1); return float3(k % n.x, 0, c * c); } return float3(k % n.x, (k / n.x) % n.y, (float)(k / (n.x * n.y)) / (n.z - 1)); }
    struct Map { float4 a : SV_Target0; float4 b : SV_Target1; };
    Map both(float4 a, int l, float3 g) { Map o; o.a = a; o.b = code(l, a.y, g); return o; }
    ENDCG

    SubShader
    {
        Cull Off ZWrite Off ZTest Always
        Pass { Name "Now" CGPROGRAM
            #pragma fragment now
            ENDCG }
        Pass { Name "Low pattern" CGPROGRAM
            #pragma fragment frag
            float4 frag(float4 pos : SV_Position) : SV_Target { return float4(pattern(place(pos)), 0, 1); }
            ENDCG }
        Pass { Name "Tower pattern" CGPROGRAM
            #pragma fragment frag
            float4 frag(float4 pos : SV_Position) : SV_Target { return float4(saturate(towers(place(pos))), 0, 1); }
            ENDCG }
        Pass { Name "Low" CGPROGRAM
            #pragma fragment frag
            Map frag(float4 pos : SV_Position) { const float3 g = place(pos); return both(float4(low(g, here(g)), 0, 1), 0, g); }
            ENDCG }
        Pass { Name "Towers" CGPROGRAM
            #pragma fragment frag
            Map frag(float4 pos : SV_Position) { const float3 g = place(pos); return both(float4(high(here(g)), 0, 1), 1, g); }
            ENDCG }
        Pass { Name "Rain" CGPROGRAM                      // rain: cover and kind (0 mist, 1/4 rain, 1/2 thunder, 1 snow); falling snow; the same for the wet ground
            #pragma fragment frag
            Map frag(float4 pos : SV_Position)
            {
                const float3 g = place(pos); const Here h = here(g); const float shaft = ramp(h.tower.y, .12, .7) * ramp(abs(h.air.z), .04, .35), wide = ramp(abs(h.air.z), .2, 1.4) * ramp(h.air.x, .3, .7) * .75, c = max(shaft, wide), cold = ramp(-h.air.z, -.02, .02);
                return both(float4(c, lerp(.25 + .25 * shaft, 1, cold), c * cold, c * (1 - cold)), 2, g);
            }
            ENDCG }
        Pass { Name "Mist" CGPROGRAM                      // cover, and height of its top above the sea: the terrain itself then cuts it into valleys
            #pragma fragment frag
            float4 frag(float4 pos : SV_Position) : SV_Target 
            {
                const float3 g = place(pos); const float m = here(g).mist; const float2 h = tex2Dlod(_Ground, float4(uvOf(g), 0, 0)).xy; const float top = h.y + 40 + (h.x > 0 ? 260 : 170) * ramp(m, .1, .9);
                return float4(ramp(m, .08, .6), saturate((top - 60) / 2540), 0, 1);
            }
            ENDCG }
        Pass { Name "Low from afar" CGPROGRAM             // the layers as seen from orbit and in map view: brightness (times cover) and cover, lit by the Sun as it stands
            #pragma fragment frag
            float4 frag(float4 pos : SV_Position) : SV_Target
            {
                const float3 g = place(pos); const Here h = here(g); const float2 c = low(g, h); const float x = c.x / _Shape.z, thick = ramp(x, .17, .78) * .88 * lerp(.6, 1, ramp(h.air.x, .45, .8));        // as our painted map from afar: thin cloud hardly shows, .3 of cover a tenth, .55 a half. Fair weather's heaps are smaller than a texel and let the ground through, so that storms stand out
                const float veil = _Light.w * ramp(h.air.x, .6, 1) * h.pattern.x, a = thick + veil * (1 - thick); if (a <= .004) return 0;        // a thin veil between the clouds of a storm
                return float4((a * sunlit(g, max(lowTop(c), 2500), lerp(.8, .74 + .26 * ramp(x, .4, .95), thick / a))).xxx, a);
            }
            ENDCG }
        Pass { Name "Towers from afar" CGPROGRAM
            #pragma fragment frag
            float4 frag(float4 pos : SV_Position) : SV_Target
            {
                const float3 g = place(pos); const Here h = here(g); const float2 c = high(h); const float a = ramp(c.x / _Shape.x, .15, .85) * .93; if (a <= 0) return 0; return float4((a * sunlit(g, towerTop(c), .85 + .15 * h.pattern.x)).xxx, a);
            }
            ENDCG }
        Pass { Name "Wet" CGPROGRAM
            #pragma fragment frag
            float4 frag(float4 pos : SV_Position) : SV_Target { return saturate((tex2Dlod(_Src, float4(pos.xy * _Size.xy, 0, 0)).w - .4) / .6); }
            ENDCG }
        Pass { Name "Small" CGPROGRAM                     // for the main program: cover and height of low clouds and towers
            #pragma fragment frag
            float4 frag(float4 pos : SV_Position) : SV_Target { const float4 uv = float4(pos.xy * _Size.xy, 0, 0); return float4(tex2Dlod(_Src, uv).xy, tex2Dlod(_Src2, uv).xy); }
            ENDCG }
        Pass { Name "Tops" CGPROGRAM                      // how high the clouds reach, for their shadows
            #pragma fragment frag
            float4 frag(float4 pos : SV_Position) : SV_Target { const float3 g = place(pos); const Here h = here(g); return float4(max(lowTop(low(g, h)), .6 * towerTop(high(h))) / 14e3, 0, 0, 1); }
            ENDCG }
        Pass { Name "High" CGPROGRAM
            #pragma fragment frag
            Map frag(float4 pos : SV_Position) { const float3 g = place(pos); return both(float4(cirrus(g), 0, 1), 5, g); }
            ENDCG }
        Pass { Name "High from afar" CGPROGRAM
            #pragma fragment frag
            float4 frag(float4 pos : SV_Position) : SV_Target { const float3 g = place(pos); const float a = cirrus(g).x; if (a <= .004) return 0; return float4((a * .95 * _Slide.w).xxx, a); }
            ENDCG }
        Pass { Name "Table" CGPROGRAM                     // for every number of the kind map, upwards through the layer: how much cloud, how dense
            #pragma fragment frag
            float4 frag(float4 pos : SV_Position) : SV_Target
            {
                const float3 k = decode(_Layer, pos.x * _Size.x); const float2 z = span(_Layer, k.x, k.y); const float h = (lerp(_Shell.x, _Shell.y, (pos.y - .5) / (1 / _Size.y - 1)) - z.x) / (z.y - z.x); if (h < 0 || h > 1) return 0;
                const float t = k.z * (_Shell.z - 1); const int i = min((int)t, 10); const float dense = lerp(_Dense[i], _Dense[min(i + 1, (int)_Shell.z - 1)], t - i); const float2 c = tex2Dlod(_Curve, float4(k.z * (127 / 128.) + .5 / 128, h * (127 / 128.) + .5 / 128, 0, 0)).xy; return float4(c.x, c.y * dense / _Shell.w, 0, 1);
            }
            ENDCG }
        Pass { Name "Sums" CGPROGRAM                      // EVE's sums over the height, for shadows: by number of the kind map and cover
            #pragma fragment frag
            float4 frag(float4 pos : SV_Position) : SV_Target { const float3 k = decode(_Layer, pos.x * _Size.x); const float2 z = span(_Layer, k.x, k.y); return tex2Dlod(_Sums, float4(k.z * (127 / 128.) + .5 / 128, pos.y * _Size.y, 0, 0)) * ((z.y - z.x) / _Shell.z); }
            ENDCG }
    }
}
