[domain("tri")] I dom(K k, const OutputPatch<C, 3> v, float3 b : SV_DomainLocation)
{
    I o; o.p = v[0].p * b.x + v[1].p * b.y + v[2].p * b.z; o.n = normalize(v[0].n * b.x + v[1].n * b.y + v[2].n * b.z); o.c = v[0].c * b.x + v[1].c * b.y + v[2].c * b.z; float3 at = o.p; float d = distance(at, _GrEye.xyz), f = Far(d);
    [branch] if (_Tess * _GrTess > .5 && f > 0) { f *= Flat(at); [branch] if (f > 0) { float w = d * 7 / _GrEye.w, r; Least = 2.5; float3 p = Rel(at); at += o.n * f * Look(p, Alt(at), Turn(o.n), dot(o.n, UpAt(at)), Bare(p, w, Alt(at), dot(o.n, UpAt(at)), o.c, Patches(p, w)), float3(w, 0, 0), float3(0, w * .7, w), r).h; } }
    o.pos = mul(UNITY_MATRIX_VP, float4(at - (SHADE ? o.n * .05 : 0), 1)); if (SHADE) o.pos = UnityApplyLinearShadowBias(o.pos); return o;
}
