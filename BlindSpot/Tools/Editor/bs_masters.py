"""Master material definitions as plain data; no `unreal` import, so the HLSL can be compiled outside the engine.

A master is a list of nodes in dependency order. bs_materials.py turns `("name", "float3", "hlsl")` into a Custom
expression whose inputs are all previously known names that occur in the code, and textures into sample parameters.
tests: python3 Tools/Editor/check_shaders.py /path/to/dxc

Names available everywhere: UV (TexCoord 0), WP (world position, cm), VN (vertex normal, world), VC (vertex colour, float4),
T (game time, s), CamD (distance to the camera, cm), LP (position in the mesh, cm; world position offset only),
PIR (random number per instance), EyeA (exposure of the view).
Parameters written by C++ through MPC_Weather: see WEATHER.
"""
WEATHER = {  # BSWeatherController / BSRippleSubsystem -> /Game/BlindSpot/Materials/MPC_Weather
    "scalars": {"RainIntensity": 0.0, "WindStrength": 0.3, "WindGust": 0.15, "Wetness": 0.0, "LightningFlash": 0.0},
    "vectors": {"WindDirection": (0.8, 0.6, 0.0, 0.0), "LightningDirection": (0.0, 0.0, 1.0, 0.0),
                **{f"Ripple_{i}": (0.0, 0.0, -1000.0, 0.0) for i in range(8)}},
}
GAME = {"scalars": {"Reality": 1.0, "Wind": 0.3, "Wetness": 0.0}, "vectors": {}}  # MPC_BlindSpot, not written by C++ yet

W, B, N0, ORM0 = "T_BS_White", "T_BS_Black", "T_BS_FlatN", "T_BS_DefaultORM"
COLOR, NORMAL, MASKS = "Color", "Normal", "Masks"

# --- shared snippets ---------------------------------------------------------------------------------------------
UV_NODE = ("uv", "float2", "return UV * float2(TilingU > 0 ? TilingU : Tiling, TilingV > 0 ? TilingV : Tiling);")
UV_PARAMS = {"Tiling": 1.0, "TilingU": 0.0, "TilingV": 0.0}

# Dominant-axis world projection. Only feeds low-contrast masks, so the hard axis switch is invisible.
PLANE = """float3 an = abs(VN);
float2 p = an.z > max(an.x, an.y) ? WP.xy : (an.x > an.y ? WP.yz : WP.xz);
return p / (100.0 * max(MacroScale, 0.05));"""

# Expanding rings of rain drops on a jittered grid. Returns the world-space slope (dh/dx, dh/dy).
RAIN_RINGS = """float2 slope = 0;
[loop] for (int layer = 0; layer < 2; layer++)
{
    float cell = layer == 0 ? 17.0 : 11.0;
    float2 g = WP.xy / cell + layer * 7.31;
    float2 id = floor(g);
    [loop] for (int k = 0; k < 9; k++)
    {
        float2 c = id + float2(k % 3 - 1, k / 3 - 1);
        float3 h = frac(sin(float3(dot(c, float2(127.1, 311.7)), dot(c, float2(269.5, 183.3)), dot(c, float2(419.2, 371.9)))) * 43758.5453);
        float period = lerp(0.9, 1.7, h.z);
        float n = floor(T / period + h.x);
        float age = frac(T / period + h.x);
        float on = step(frac(sin(dot(c + n, float2(12.99, 78.23))) * 43758.5453), RAIN);
        float2 d = (g - c - 0.25 - 0.5 * h.xy) * cell;
        float r = max(length(d), 0.01);
        float x = r - age * period * 15.0;
        slope += on * (d / r) * cos(x * 2.4) * exp(-x * x * 0.35) * (1 - age) * (1 - age);
    }
}
return slope;"""

RIPPLES = """float4 R[8] = { Ripple_0, Ripple_1, Ripple_2, Ripple_3, Ripple_4, Ripple_5, Ripple_6, Ripple_7 };
float2 slope = 0;
[loop] for (int i = 0; i < 8; i++)
{
    float age = T - R[i].z;
    if (age > 0 && age < 6)
    {
        float2 d = WP.xy - R[i].xy;
        float r = max(length(d), 0.5);
        float x = r - age * 42.0;
        float env = exp(-age * 0.75) * exp(-x * x * 0.0035) * saturate(r / 6.0);
        slope += (d / r) * cos(x * 0.42) * env * R[i].w;
    }
}
return slope;"""

# Film (thin, follows texture) and puddles (standing water in low noise areas, floors only).
WET = """float up = smoothstep(0.75, 0.95, VN.z);
float n = Macro.r * 0.65 + Macro2.g * 0.35;
float pud = PuddleAmount > 0 ? smoothstep(1 - PuddleAmount, 1 - PuddleAmount + max(PuddleSoftness, 0.01), 1 - n) * up : 0;
float patchy = lerp(1, smoothstep(0.25, 0.7, Macro2.r), DryPatches);
float film = saturate(Wetness + RainWet * Wetness_W * lerp(0.35, 1, up)) * patchy;
film = saturate(max(film, VertexWet * VC.g));
return float2(film, pud * saturate(Wetness * 2 + RainWet * Wetness_W));"""

NORMAL_BLEND = """float2 n = Nm.xy * NormalStrength + Dn.xy * DetailStrength * saturate(1 - CamD / 600.0);
n *= lerp(1, WetFlatten, wet.x);
n = lerp(n, rings * 0.10, wet.y);
return normalize(float3(n, 1));"""

SURFACE_SCALARS = {
    **UV_PARAMS, "UseORM": 0.0, "RoughnessScale": 1.0, "Roughness": 0.6, "Metallic": 0.0, "Specular": 0.5, "AOStrength": 1.0,
    "NormalStrength": 1.0, "DetailTiling": 6.0, "DetailStrength": 0.15,
    "MacroScale": 3.0, "MacroStrength": 0.25, "RoughnessVariation": 0.12, "DirtStrength": 0.0,
    "Wetness": 0.0, "RainWet": 0.0, "WetRoughness": 0.07, "WetDarkening": 0.72, "WetFlatten": 0.35, "DryPatches": 0.6,
    "PuddleAmount": 0.0, "PuddleSoftness": 0.12,
    "VertexDirt": 0.0, "VertexWet": 0.0, "VertexTint": 0.0, "EmissiveStrength": 0.0, "EmissiveScale": 1.0,
}
SURFACE_NODES = [
    UV_NODE,
    ("sample", "BCs", "BC", "uv"), ("sample", "Nm", "N", "uv"), ("sample", "Os", "ORM", "uv"), ("sample", "Em", "E", "uv"),
    ("plane", "float2", PLANE),
    ("sample", "Macro", "Noise", "plane"),
    ("plane2", "float2", "return plane * 5.3 + 0.37;"), ("sample", "Macro2", "Noise", "plane2"),
    ("duv", "float2", "return uv * DetailTiling;"), ("sample", "Dn", "DetailN", "duv"),
    ("wet", "float2", WET),
    ("rings", "float2", "if (wet.y * RainIntensity < 0.01 || CamD > 1500) return float2(0, 0);\n" + RAIN_RINGS.replace("RAIN", "RainIntensity")),
    ("color", "float3", """float3 c = BCs.rgb * Tint.rgb * lerp(1, VC.rgb, VertexTint);
c *= lerp(1, 0.62 + 0.76 * (Macro.r * 0.6 + Macro2.r * 0.4), MacroStrength);
float dirt = saturate(DirtStrength * smoothstep(0.35, 0.8, Macro.g * 0.6 + Macro2.b * 0.2 + (1 - Os.r) * 0.6) + VertexDirt * (1 - VC.r));
c = lerp(c, c * DirtColor.rgb, dirt);
float dryRough = lerp(Roughness, Os.g * RoughnessScale, UseORM);
float porous = saturate((dryRough - 0.15) / 0.5);
return c * lerp(1, WetDarkening, max(wet.x, wet.y) * porous);"""),
    ("rough", "float", """float r = lerp(Roughness, Os.g * RoughnessScale, UseORM);
r += (Macro2.g - 0.5) * RoughnessVariation;
r = lerp(r, min(r, WetRoughness + 0.10 * Macro2.b), wet.x);
return clamp(lerp(r, 0.02, wet.y), 0.02, 1);"""),
    ("metal", "float", "return saturate(lerp(Metallic, Os.b, UseORM)) * (1 - wet.y);"),
    ("spec", "float", "return lerp(Specular, 0.28, max(wet.x * 0.5, wet.y));"),
    ("ao", "float", "return lerp(1, Os.r, UseORM * AOStrength);"),
    ("nrm", "float3", NORMAL_BLEND),
    ("emit", "float3", "return Em.rgb * EmissiveColor.rgb * EmissiveStrength * EmissiveScale;"),
    ("mask", "float", "return BCs.a;"),
]
SURFACE_OUT = {"BASE_COLOR": "color", "ROUGHNESS": "rough", "METALLIC": "metal", "SPECULAR": "spec", "AMBIENT_OCCLUSION": "ao",
               "NORMAL": "nrm", "EMISSIVE_COLOR": "emit", "OPACITY_MASK": "mask"}
SURFACE_TEX = {"BC": (W, COLOR), "N": (N0, NORMAL), "ORM": (ORM0, MASKS), "E": (W, COLOR),
               "DetailN": ("T_BS_DetailN", NORMAL), "Noise": ("T_BS_Noise", MASKS)}

WIND = """float gust = WindStrength * 0.35 + WindGust;
float h = max(LP.z, 0) / 100.0;
float ph = dot(floor(WP.xy / 400.0), float2(1.7, 2.3));
float sway = sin(T * 0.9 + ph) * 0.6 + sin(T * 2.1 + ph * 1.7) * 0.4;
float3 o = WindDirection.xyz * (0.6 + 0.4 * sway) * h * h * WindSway * gust;
float3 q = WP * 0.031;
o += float3(sin(T * 5.1 + q.x + q.z), sin(T * 6.3 + q.y), sin(T * 4.4 + q.x + q.y)) * WindFlutter * gust;
return o * saturate(1 - CamD / 5000.0);"""

# Rain on a pane. drops: RG normal, B coverage, A phase. Each drop appears, sits and dries; streaks run down in V.
RAIN_GLASS = """float amount = saturate(RainAmount * lerp(1, RainIntensity, RainFromWeather));
float2 ruv = uv - (Wiper.xy);
float rad = length(ruv);
float inside = step(Wiper.z, rad) * step(rad, Wiper.w);
float swing = (atan2(-ruv.y, ruv.x) - WiperArc.x) / max(WiperArc.y - WiperArc.x, 0.01);
inside *= step(0, swing) * step(swing, 1);
float hit = acos(clamp(1 - 2 * swing, -1, 1)) / 6.2832;
float since = min(frac(WiperPhase - hit), frac(WiperPhase + hit));
amount *= 1 - inside * WiperClear * lerp(1, 0.25, smoothstep(0.1, 0.9, since));
float life = frac(T * 0.045 + Dr.a);
float dropOn = step(frac(Dr.a * 7.13), amount) * smoothstep(0.0, 0.03, life) * smoothstep(1.0, 0.7, life);
float d = saturate(Dr.b * dropOn * 2);
float head = frac(uv.y * DropTiling * 0.25 - T * StreakSpeed * (0.4 + St.a) + St.a * 9.0);
float trail = smoothstep(0.0, 0.75, head) * smoothstep(1.0, 0.97, head);
float s = saturate(St.b * 1.5) * trail * step(frac(St.a * 5.7), amount * 0.8);
float2 nrm = (Dr.rg * 2 - 1) * d + (St.rg * 2 - 1) * s * (1 - d);
return float4(nrm, max(d, s), amount);"""

MASTERS = {
    "M_Surface": dict(shading="DEFAULT_LIT", blend="OPAQUE", scalars=SURFACE_SCALARS,
                      vectors={"Tint": (1, 1, 1), "DirtColor": (0.32, 0.27, 0.2), "EmissiveColor": (1, 1, 1)},
                      textures=SURFACE_TEX, nodes=SURFACE_NODES, out=SURFACE_OUT,
                      usage=("SKELETAL_MESH", "INSTANCED_STATIC_MESHES", "NANITE")),
    "M_Emissive": dict(shading="DEFAULT_LIT", blend="OPAQUE",
                       scalars={**UV_PARAMS, "UseORM": 0.0, "RoughnessScale": 1.0, "Roughness": 0.35, "Metallic": 0.0, "NormalStrength": 1.0,
                                "EmissiveStrength": 1.0, "EmissiveScale": 1.0, "HotCore": 0.0},
                       vectors={"Tint": (1, 1, 1), "EmissiveColor": (1, 1, 1)},
                       textures={k: SURFACE_TEX[k] for k in ("BC", "N", "ORM", "E")},
                       nodes=[UV_NODE, ("sample", "BCs", "BC", "uv"), ("sample", "Nm", "N", "uv"), ("sample", "Os", "ORM", "uv"), ("sample", "Em", "E", "uv"),
                              ("color", "float3", "return BCs.rgb * Tint.rgb * 0.5;"),
                              ("rough", "float", "return clamp(lerp(Roughness, Os.g * RoughnessScale, UseORM), 0.02, 1);"),
                              ("metal", "float", "return lerp(Metallic, Os.b, UseORM);"),
                              ("nrm", "float3", "return normalize(float3(Nm.xy * NormalStrength, 1));"),
                              ("emit", "float3", "float f = saturate(dot(VN, normalize(CamV)));\n"
                               "return Em.rgb * BCs.rgb * Tint.rgb * EmissiveColor.rgb * EmissiveStrength * EmissiveScale * lerp(1, 0.4 + 1.6 * f * f, HotCore);")],
                       out={"BASE_COLOR": "color", "ROUGHNESS": "rough", "METALLIC": "metal", "NORMAL": "nrm", "EMISSIVE_COLOR": "emit"},
                       usage=("SKELETAL_MESH", "INSTANCED_STATIC_MESHES", "NANITE")),
    "M_Decal": dict(domain="DEFERRED_DECAL", shading="DEFAULT_LIT", blend="TRANSLUCENT",
                    scalars={**UV_PARAMS, "UseORM": 0.0, "RoughnessScale": 1.0, "Roughness": 0.7, "Metallic": 0.0, "NormalStrength": 1.0, "Opacity": 1.0, "EdgeNoise": 0.0},
                    vectors={"Tint": (1, 1, 1)},
                    textures={"BC": (W, COLOR), "N": (N0, NORMAL), "ORM": (ORM0, MASKS), "Noise": ("T_BS_Noise", MASKS)},
                    nodes=[UV_NODE, ("sample", "BCs", "BC", "uv"), ("sample", "Nm", "N", "uv"), ("sample", "Os", "ORM", "uv"), ("sample", "Nz", "Noise", "uv"),
                           ("color", "float3", "return BCs.rgb * Tint.rgb;"),
                           ("rough", "float", "return clamp(lerp(Roughness, Os.g * RoughnessScale, UseORM), 0.02, 1);"),
                           ("metal", "float", "return lerp(Metallic, Os.b, UseORM);"),
                           ("nrm", "float3", "return normalize(float3(Nm.xy * NormalStrength, 1));"),
                           ("alpha", "float", "return saturate(BCs.a * Opacity * lerp(1, smoothstep(0.2, 0.6, Nz.g), EdgeNoise));")],
                    out={"BASE_COLOR": "color", "ROUGHNESS": "rough", "METALLIC": "metal", "NORMAL": "nrm", "OPACITY": "alpha"}, usage=()),
    # Two-sided foliage shading also for cloth: the lit curtain with a figure behind it needs transmitted light with shadows.
    "M_Cloth": dict(shading="TWO_SIDED_FOLIAGE", blend="OPAQUE", two_sided=True,
                    scalars={**UV_PARAMS, "UseORM": 0.0, "RoughnessScale": 1.0, "Roughness": 0.85, "NormalStrength": 1.0, "DetailTiling": 10.0, "DetailStrength": 0.2,
                             "Wetness": 0.0, "Translucency": 0.0, "Fuzz": 0.15, "ClothSway": 0.0, "SwayPivotZ": 0.0, "AOStrength": 1.0},
                    vectors={"Tint": (1, 1, 1)},
                    textures={k: SURFACE_TEX[k] for k in ("BC", "N", "ORM", "DetailN")},
                    nodes=[UV_NODE, ("sample", "BCs", "BC", "uv"), ("sample", "Nm", "N", "uv"), ("sample", "Os", "ORM", "uv"),
                           ("duv", "float2", "return uv * DetailTiling;"), ("sample", "Dn", "DetailN", "duv"),
                           ("color", "float3", """float f = 1 - saturate(dot(VN, normalize(CamV)));
return BCs.rgb * Tint.rgb * lerp(1, 0.55, Wetness) * (1 + Fuzz * f * f * f * 3 * (1 - Wetness));"""),
                           ("rough", "float", "return clamp(lerp(lerp(Roughness, Os.g * RoughnessScale, UseORM), 0.38, Wetness * 0.8), 0.05, 1);"),
                           ("spec", "float", "return 0.3;"),
                           ("ao", "float", "return lerp(1, Os.r, UseORM * AOStrength);"),
                           ("nrm", "float3", "return normalize(float3(Nm.xy * NormalStrength + Dn.xy * DetailStrength, 1));"),
                           ("sss", "float3", "return color * Translucency;"),
                           ("mask", "float", "return BCs.a;"),
                           ("wpo", "float3", """float k = saturate(abs(LP.z - SwayPivotZ) / 200.0);
float s = sin(T * 1.1 + WP.x * 0.02 + WP.y * 0.017) * 0.6 + sin(T * 2.7 + WP.z * 0.03) * 0.4;
return float3(0.7, 0.7, 0) * s * k * k * ClothSway;""")],
                    out={"BASE_COLOR": "color", "ROUGHNESS": "rough", "SPECULAR": "spec", "AMBIENT_OCCLUSION": "ao", "NORMAL": "nrm", "SUBSURFACE_COLOR": "sss",
                         "OPACITY_MASK": "mask", "WORLD_POSITION_OFFSET": "wpo"},
                    usage=("SKELETAL_MESH", "INSTANCED_STATIC_MESHES", "NANITE", "CLOTHING")),
    "M_Foliage": dict(shading="TWO_SIDED_FOLIAGE", blend="MASKED", two_sided=True, clip=0.4,
                      scalars={**UV_PARAMS, "UseORM": 0.0, "RoughnessScale": 1.0, "Roughness": 0.6, "NormalStrength": 1.0, "Transmission": 0.45, "RainWet": 0.8,
                               "HueVariation": 0.2, "WindSway": 0.05, "WindFlutter": 0.6},
                      vectors={"Tint": (1, 1, 1)},
                      textures={**{k: SURFACE_TEX[k] for k in ("BC", "N", "ORM", "Noise")}},
                      nodes=[UV_NODE, ("sample", "BCs", "BC", "uv"), ("sample", "Nm", "N", "uv"), ("sample", "Os", "ORM", "uv"),
                             ("huv", "float2", "return WP.xy / 900.0;"), ("sample", "Nz", "Noise", "huv"),
                             ("color", "float3", """float3 c = BCs.rgb * Tint.rgb;
c *= lerp(float3(1, 1, 1), lerp(float3(0.75, 0.85, 0.6), float3(1.2, 1.1, 0.95), Nz.r), HueVariation);
return c * lerp(1, 0.72, RainWet * Wetness_W);"""),
                             ("rough", "float", "return clamp(lerp(lerp(Roughness, Os.g * RoughnessScale, UseORM), 0.22, RainWet * Wetness_W * 0.8), 0.05, 1);"),
                             ("ao", "float", "return lerp(1, Os.r, UseORM);"),
                             ("nrm", "float3", "return normalize(float3(Nm.xy * NormalStrength, 1));"),
                             ("sss", "float3", "return color * float3(0.95, 1.1, 0.55) * Transmission;"),
                             ("mask", "float", "return BCs.a;"),
                             ("wpo", "float3", WIND)],
                      out={"BASE_COLOR": "color", "ROUGHNESS": "rough", "AMBIENT_OCCLUSION": "ao", "NORMAL": "nrm", "SUBSURFACE_COLOR": "sss", "OPACITY_MASK": "mask",
                           "WORLD_POSITION_OFFSET": "wpo"},
                      usage=("INSTANCED_STATIC_MESHES", "NANITE")),
    # Mask M: R veins, G extra wetness, B thinness (more scattering).
    "M_Skin": dict(shading="SUBSURFACE", blend="OPAQUE",
                   scalars={**UV_PARAMS, "UseORM": 0.0, "RoughnessScale": 1.0, "Roughness": 0.5, "NormalStrength": 1.0, "AOStrength": 1.0,
                            "PoreTiling": 14.0, "PoreStrength": 0.35, "VeinStrength": 0.6, "SkinWet": 0.7, "WetRoughMin": 0.25, "WetRoughMax": 0.45,
                            "SubsurfaceAmount": 0.25, "Specular": 0.5},
                   vectors={"Tint": (1, 1, 1), "VeinColor": (0.30, 0.27, 0.46), "SubsurfaceColor": (0.30, 0.38, 0.46)},
                   textures={"BC": (W, COLOR), "N": (N0, NORMAL), "ORM": (ORM0, MASKS), "M": (B, MASKS), "PoreN": ("T_BS_PoreN", NORMAL), "Noise": ("T_BS_Noise", MASKS)},
                   nodes=[UV_NODE, ("sample", "BCs", "BC", "uv"), ("sample", "Nm", "N", "uv"), ("sample", "Os", "ORM", "uv"), ("sample", "Ms", "M", "uv"),
                          ("puv", "float2", "return uv * PoreTiling;"), ("sample", "Pn", "PoreN", "puv"),
                          ("wuv", "float2", "return uv * 3.0;"), ("sample", "Nz", "Noise", "wuv"),
                          ("film", "float", "return saturate(SkinWet * smoothstep(0.15, 0.65, Nz.r * 0.6 + Nz.g * 0.4 + Ms.g));"),
                          ("color", "float3", """float3 c = BCs.rgb * Tint.rgb;
c = lerp(c, c * VeinColor.rgb * 2.0, saturate(Ms.r * VeinStrength));
return c * lerp(1, 0.86, film);"""),
                          ("rough", "float", """float r = lerp(Roughness, Os.g * RoughnessScale, UseORM);
float w = lerp(WetRoughMin, WetRoughMax, Nz.b);
return clamp(lerp(r, w, film), 0.05, 1);"""),
                          ("spec", "float", "return Specular;"),
                          ("ao", "float", "return lerp(1, Os.r, UseORM * AOStrength);"),
                          ("nrm", "float3", "return normalize(float3(Nm.xy * NormalStrength + Pn.xy * PoreStrength * lerp(1, 0.55, film) * saturate(1 - CamD / 900.0), 1));"),
                          ("sss", "float3", "return SubsurfaceColor.rgb * SubsurfaceAmount * (0.6 + 0.8 * Ms.b);"),
                          ("dens", "float", "return 0.85;")],
                   out={"BASE_COLOR": "color", "ROUGHNESS": "rough", "SPECULAR": "spec", "AMBIENT_OCCLUSION": "ao", "NORMAL": "nrm", "SUBSURFACE_COLOR": "sss", "OPACITY": "dens"},
                   usage=("SKELETAL_MESH", "CLOTHING")),
    # BC.a = dirt cover. RainAmount > 0 turns on animated drops and streaks (UV V must point down the pane).
    # Wiper = (pivot u, pivot v, inner radius, outer radius) in UV; WiperClear 1 wipes the arc between the angles
    # WiperArc.xy (radians, 0 = +U, up = towards -V) in step with WiperPhase 0..1 (there and back); 0 leaves the rain alone.
    "M_Glass": dict(shading="DEFAULT_LIT", blend="TRANSLUCENT", two_sided=True, translucency="SURFACE_PER_PIXEL", ssr=True,
                    scalars={**UV_PARAMS, "UseORM": 0.0, "UseBC": 0.0, "RoughnessScale": 1.0, "Roughness": 0.04, "NormalStrength": 1.0, "Opacity": 0.05, "GlassTint": 0.92,
                             "RainAmount": 0.0, "RainFromWeather": 1.0, "DropTiling": 2.0, "StreakSpeed": 0.35, "DropRefraction": 0.05, "WiperClear": 0.0, "WiperPhase": 0.0, "EmissiveStrength": 0.0},
                    vectors={"Tint": (1, 1, 1), "Wiper": (0, 0, 0, 0), "WiperArc": (0.1, 2.7, 0, 0)},
                    textures={"BC": (W, COLOR), "N": (N0, NORMAL), "ORM": (ORM0, MASKS), "E": (W, COLOR), "Drops": ("T_BS_Drops", MASKS), "Streaks": ("T_BS_Streaks", MASKS)},
                    nodes=[UV_NODE, ("sample", "BCs", "BC", "uv"), ("sample", "Nm", "N", "uv"), ("sample", "Os", "ORM", "uv"),
                           ("dropuv", "float2", "return uv * DropTiling;"), ("sample", "Dr", "Drops", "dropuv"), ("sample", "St", "Streaks", "dropuv"),
                           ("rain", "float4", RAIN_GLASS),
                           ("dirt", "float", "return BCs.a * UseBC;"),
                           ("fres", "float", "float f = 1 - saturate(abs(dot(VN, normalize(CamV))));\nreturn 0.04 + 0.96 * f * f * f * f * f;"),
                           ("color", "float3", "return lerp(Tint.rgb * (1 - GlassTint) * 0.2, BCs.rgb * Tint.rgb, saturate(dirt * 1.5));"),
                           ("rough", "float", "return clamp(lerp(lerp(Roughness, Os.g * RoughnessScale, UseORM * dirt), 0.03, rain.z), 0.02, 1);"),
                           ("spec", "float", "return 0.5;"),
                           ("nrm", "float3", "return normalize(float3(Nm.xy * NormalStrength * UseBC + rain.xy * 1.4, 1));"),
                           ("alpha", "float", "return saturate(max(Opacity + (1 - GlassTint) * 0.6, dirt) + fres * 0.75 + rain.z * 0.16);"),
                           ("sample", "Em", "E", "uv"), ("emit", "float3", "return Em.rgb * EmissiveStrength;"),
                           ("refr", "float", "return 1 + rain.z * DropRefraction;")],
                    out={"EMISSIVE_COLOR": "emit", "BASE_COLOR": "color", "ROUGHNESS": "rough", "SPECULAR": "spec", "NORMAL": "nrm", "OPACITY": "alpha", "REFRACTION": "refr"},
                    usage=("INSTANCED_STATIC_MESHES", "SKELETAL_MESH")),
    # Single layer water: absorption over the real path length, sharp Lumen reflection, ripple rings through a world normal.
    # WaterDepth (cm): distance at which `Visibility` of the light is left. The basement uses WaterDepth 12, Visibility 0.05.
    "M_Water": dict(shading="SINGLE_LAYER_WATER", blend="OPAQUE", world_normal=True,
                    scalars={**UV_PARAMS, "Roughness": 0.02, "RoughnessScale": 1.0, "NormalStrength": 1.0, "Opacity": 0.95, "WaterDepth": 20.0, "RippleStrength": 1.0,
                             "RainRings": 1.0, "SwellStrength": 0.015, "DustFilm": 0.05},
                    vectors={"Tint": (0.012, 0.014, 0.013)},
                    textures={"N": (N0, NORMAL), "Noise": ("T_BS_Noise", MASKS)},
                    nodes=[UV_NODE,
                           ("suv", "float2", "return WP.xy / 340.0 + T * float2(0.006, 0.004);"), ("sample", "S1", "Noise", "suv"),
                           ("suv2", "float2", "return WP.xy / 210.0 - T * float2(0.005, 0.007);"), ("sample", "S2", "Noise", "suv2"),
                           ("ring", "float2", RIPPLES),
                           ("rings", "float2", "if (RainIntensity * RainRings < 0.01 || CamD > 1500) return float2(0, 0);\n" + RAIN_RINGS.replace("RAIN", "RainIntensity * RainRings")),
                           ("nrm", "float3", """float2 s = ring * 0.22 * RippleStrength + rings * 0.09 * RainRings + (float2(S1.g, S2.g) - 0.5) * SwellStrength;
return normalize(float3(-s, 1));"""),
                           ("color", "float3", "return Tint.rgb * 0.5;"),
                           ("rough", "float", "return clamp(Roughness * RoughnessScale + DustFilm * smoothstep(0.55, 0.9, S1.r * S2.r * 1.6), 0.01, 1);"),
                           ("spec", "float", "return 0.255;"),
                           ("alpha", "float", "return 0;"),
                           ("absorb", "float3", "float3 a = float3(1.0, 0.86, 0.95) * -log(1 - clamp(Opacity, 0.02, 0.995)) / max(WaterDepth, 0.5);\nreturn a;"),
                           ("scatter", "float3", "return Tint.rgb * 0.02;"),
                           ("phaseg", "float", "return 0.2;"),
                           ("behind", "float3", "return float3(1, 1, 1);")],
                    out={"BASE_COLOR": "color", "ROUGHNESS": "rough", "SPECULAR": "spec", "NORMAL": "nrm", "OPACITY": "alpha"},
                    water={"ScatteringCoefficients": "scatter", "AbsorptionCoefficients": "absorb", "PhaseG": "phaseg", "ColorScaleBehindWater": "behind"},
                    usage=("INSTANCED_STATIC_MESHES",)),
}

# Rain curtain on a card, procedural in world space, so card size and UVs do not matter. Streaks widen and fade with distance to stay stable.
FALLING = """float amount = Density * lerp(1, RainIntensity, RainFromWeather);
float h = (abs(VN.x) > abs(VN.y) ? WP.y : WP.x) + WP.z * Slant;
float sum = 0;
[loop] for (int i = 0; i < 3; i++)
{
    float w = 3.1 + i * 2.3;
    float len = 85.0 + i * 45.0;
    float col = floor(h / w + i * 5.37);
    float fx = frac(h / w + i * 5.37);
    float r = frac(sin(col * 127.1 + i * 17.3) * 43758.5453);
    float y = (WP.z + T * FallSpeed * (0.85 + 0.3 * r)) / len + r * 37.0;
    float r2 = frac(sin(col * 12.9898 + floor(y) * 78.233) * 43758.5453);
    float on = step(r2, amount);
    float px = CamD * 0.0011;
    float half_w = max(0.07, px) / w;
    float fy = frac(y);
    float cut = 0.18 + 0.3 * frac(r2 * 7.7);
    sum += on * smoothstep(half_w, 0, abs(fx - 0.2 - 0.6 * frac(r2 * 13.1))) * smoothstep(0, 0.03, fy) * smoothstep(cut, cut * 0.5, fy) * saturate(0.35 + 0.1 / max(px, 0.05));
}
return saturate(sum) * smoothstep(40, 160, CamD);"""

MASTERS["M_Rain"] = dict(shading="UNLIT", blend="TRANSLUCENT", two_sided=True,
                         scalars={"Density": 0.55, "FallSpeed": 780.0, "Slant": 0.10, "RainFromWeather": 1.0, "Opacity": 0.35, "EmissiveStrength": 0.25},
                         vectors={"Tint": (0.62, 0.76, 1.0)}, textures={},
                         nodes=[("streak", "float", FALLING), ("emit", "float3", "return Tint.rgb * EmissiveStrength * (1 + LightningFlash * 6);"),
                                ("alpha", "float", "return streak * Opacity;")],
                         out={"EMISSIVE_COLOR": "emit", "OPACITY": "alpha"}, usage=("INSTANCED_STATIC_MESHES",))
# Dust motes: thousands of tiny instanced quads, lit through the translucency volume, so they show inside light beams.
MASTERS["M_Dust"] = dict(shading="DEFAULT_LIT", blend="TRANSLUCENT", two_sided=True, translucency="VOLUMETRIC_NON_DIRECTIONAL",
                         scalars={"Opacity": 0.5, "Drift": 14.0, "DriftSpeed": 0.6}, vectors={"Tint": (0.9, 0.86, 0.78)}, textures={},
                         nodes=[("color", "float3", "return Tint.rgb;"), ("rough", "float", "return 1;"),
                                ("alpha", "float", """float d = length(UV - 0.5) * 2;
return smoothstep(1, 0.1, d) * Opacity * (0.35 + 0.65 * frac(PIR * 7.3)) * smoothstep(15, 60, CamD) * smoothstep(900, 500, CamD);"""),
                                ("wpo", "float3", """float a = PIR * 6.2832;
float s = T * DriftSpeed;
return float3(sin(s * 0.31 + a) * 0.6 + sin(s * 0.83 + a * 3) * 0.4, sin(s * 0.27 + a * 2) * 0.6 + sin(s * 0.71 + a * 5) * 0.4, sin(s * 0.19 + a * 7) * 0.8) * Drift;""")],
                         out={"BASE_COLOR": "color", "ROUGHNESS": "rough", "OPACITY": "alpha", "WORLD_POSITION_OFFSET": "wpo"}, usage=("INSTANCED_STATIC_MESHES",))
# Shows a finished scene capture, so the exposure of the view is divided out (EyeA). Loaded by C++ from Materials/, not Materials/Master.
MASTERS["M_Mirror"] = dict(shading="UNLIT", blend="OPAQUE", folder="", scalars={"Brightness": 0.86, "Stains": 0.5}, vectors={"Tint": (0.94, 1.0, 0.97)},
                           textures={"ReflectionTexture": (B, COLOR), "Noise": ("T_BS_Noise", MASKS)},
                           nodes=[("uv", "float2", "return UV;"), ("sample", "Rf", "ReflectionTexture", "uv"), ("nuv", "float2", "return UV * 1.7;"), ("sample", "Nz", "Noise", "nuv"),
                                  ("emit", "float3", """float2 e = min(UV, 1 - UV);
float worn = saturate(smoothstep(0.5, 0.75, Nz.r + 0.35 * smoothstep(0.12, 0.0, min(e.x, e.y))) * Stains);
return Rf.rgb * Tint.rgb * Brightness * lerp(1, 0.18, worn) / max(EyeA, 0.0001);""")],
                           out={"EMISSIVE_COLOR": "emit"}, usage=())
MASTERS["M_Screen"] = dict(shading="DEFAULT_LIT", blend="OPAQUE", folder="",
                           scalars={"StaticAmount": 0.05, "EmissiveStrength": 6.0, "EmissiveScale": 1.0, "Scanlines": 240.0, "ScanlineStrength": 0.35, "Barrel": 0.06, "Roughness": 0.18},
                           vectors={"Tint": (0.86, 1.0, 0.93)}, textures={"ScreenTexture": (B, COLOR)},
                           nodes=[("crt", "float2", """float2 c = UV * 2 - 1;
c *= 1 + Barrel * dot(c.yx, c.yx);
float tear = step(0.985, frac(sin(floor(c.y * 24 + T * 13) * 91.7 + floor(T * 9)) * 4375.85)) * StaticAmount * 0.12;
return c * 0.5 + 0.5 + float2(tear, 0);"""), ("sample", "Sc", "ScreenTexture", "crt"),
                                  ("emit", "float3", """float2 q = floor(crt * float2(320, Scanlines));
float n = frac(sin(dot(q + floor(T * 24) * 1.37, float2(12.9898, 78.233))) * 43758.5453);
float3 v = lerp(Sc.rgb, n * 0.55, saturate(StaticAmount));
v *= 1 - ScanlineStrength * (0.5 + 0.5 * cos(crt.y * Scanlines * 6.2832));
v *= 1 + 0.12 * smoothstep(0.06, 0, abs(frac(crt.y + T * 0.11) - 0.5));
float2 e = min(crt, 1 - crt);
v *= smoothstep(0, 0.02, min(e.x, e.y)) * (1 - 0.35 * dot(UV * 2 - 1, UV * 2 - 1) * 0.5);
return v * Tint.rgb * EmissiveStrength * EmissiveScale;"""),
                                  ("color", "float3", "return float3(0.012, 0.014, 0.013);"), ("rough", "float", "return Roughness;")],
                           out={"BASE_COLOR": "color", "ROUGHNESS": "rough", "EMISSIVE_COLOR": "emit"}, usage=())

BUILTINS = {"UV": "float2", "WP": "float3", "VN": "float3", "VC": "float4", "T": "float", "CamD": "float", "CamV": "float3", "LP": "float3", "PIR": "float", "EyeA": "float"}
SIZE = {"float": 1, "float2": 2, "float3": 3, "float4": 4}
# Handled by the instance builder instead of a graph parameter.
SPECIAL_SCALARS = {"Masked": "blend mode override", "OpacityMaskClip": "mask clip override", "TwoSided": "two-sided override"}


def weather_symbol(name):
    """MPC names as they appear in the HLSL. `Wetness` is also a material parameter, hence the suffix."""
    return "Wetness_W" if name == "Wetness" else name


def symbols(spec):
    """Every identifier usable in the HLSL of a master -> HLSL type, before its own nodes."""
    s = dict(BUILTINS)
    s.update({k: "float" for k in spec["scalars"]})
    s.update({k: "float4" for k in spec["vectors"]})
    s.update({weather_symbol(k): "float" for k in WEATHER["scalars"]})
    s.update({k: "float4" for k in WEATHER["vectors"]})
    return s
