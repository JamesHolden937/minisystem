Shader "Lab/Ground" { SubShader { Tags { "RenderType" = "Opaque" }
    CGPROGRAM
    #pragma surface surf Standard nolightmap
    struct Input { float4 c : COLOR; };
    void surf(Input i, inout SurfaceOutputStandard o) { o.Albedo = i.c.rgb; o.Smoothness = 0; }
    ENDCG } }
