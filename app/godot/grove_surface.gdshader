shader_type spatial;
render_mode cull_disabled;
// Full-island sculpted miniature diorama terrain + sunlit swaying foliage (optimized for mobile GLES3).
uniform bool reference_190 = false;
uniform bool foliage = false;
uniform bool sample_enabled = false;
uniform vec2 sample_origin = vec2(-5000.0);
uniform float game_time = 0.0;
uniform sampler2D chalk_soil : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D broadleaf : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D terrain_zones : filter_linear_mipmap, repeat_disable;
uniform sampler2D material_fields : filter_linear_mipmap, repeat_enable;
uniform sampler2D island_env : filter_linear_mipmap, repeat_disable;
uniform sampler2D meadow_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D limestone_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D fluid_map : source_color, filter_linear, repeat_disable;
uniform bool fluid_enabled = false;
uniform vec4 fluid_cam_rect = vec4(0.0, 0.0, 560.0, 255.0);
uniform vec2 fluid_texel = vec2(0.00156, 0.00312);
uniform sampler2D fog_map : filter_linear, repeat_disable;
uniform bool fog_enabled = false;
uniform vec4 storm_circle = vec4(1632.0, 1024.0, 9999.0, 0.0);

varying vec3 world_pos;
varying vec3 world_normal;

void apply_tactical_atmosphere(vec2 p, vec2 island_uv, vec3 fields, inout vec3 albedo, inout vec3 emission) {
    if (fog_enabled) {
        float vis = texture(fog_map, island_uv).r;
        float haze = 1.0 - smoothstep(0.46, 0.90, vis);
        float deep = 1.0 - smoothstep(0.14, 0.44, vis);
        if (haze > 0.003) {
            float drift1 = sin(p.x * 0.011 + p.y * 0.007 + game_time * 0.22 + fields.r * 3.8);
            float drift2 = cos(p.x * 0.008 - p.y * 0.013 - game_time * 0.16 + fields.g * 4.1);
            float cloud = 0.5 + 0.5 * (drift1 * 0.55 + drift2 * 0.45);
            vec3 mist_tint = mix(vec3(0.095, 0.165, 0.195), vec3(0.145, 0.225, 0.255), cloud * 0.72);
            albedo = mix(albedo, albedo * 0.42 + mist_tint * 0.34, haze * 0.78);
            albedo = mix(albedo, mist_tint * 0.68, deep * 0.62);
            emission *= (1.0 - haze * 0.65);
            // Soft cyan-silver whisper along the live vision fringe
            float fringe = smoothstep(0.42, 0.68, vis) * (1.0 - smoothstep(0.68, 0.92, vis));
            emission += vec3(0.06, 0.14, 0.15) * fringe * (0.45 + 0.55 * cloud);
        }
    }
    if (storm_circle.w > 0.5) {
        vec2 dv = p - storm_circle.xy;
        float dist = length(dv);
        float d_edge = dist - storm_circle.z;
        float ang = atan(dv.y, dv.x);
        if (storm_circle.w < 1.5) {
            // Stage 1: subtle warning dashed border before storm contraction begins.
            float dash = smoothstep(0.15, 0.35, sin(ang * 48.0 + game_time * 0.8));
            float ring = (1.0 - smoothstep(0.0, 9.0, abs(d_edge))) * dash;
            emission += vec3(0.55, 0.78, 0.62) * ring * 0.52;
        } else {
            // Stage 2: active shrinking tidal storm outside safe radius + crisp warning rim.
            float rim = 1.0 - smoothstep(0.0, 11.0, abs(d_edge));
            float pulse = 0.78 + 0.22 * sin(game_time * 3.8 + ang * 10.0);
            emission += vec3(0.92, 0.34, 0.26) * rim * 0.68 * pulse;
            if (d_edge > 0.0) {
                float out_t = smoothstep(0.0, 110.0, d_edge);
                float swirl = 0.5 + 0.5 * sin(dist * 0.035 - game_time * 1.6 + fields.b * 4.5);
                vec3 storm_col = mix(vec3(0.24, 0.08, 0.16), vec3(0.36, 0.12, 0.22), swirl);
                albedo = mix(albedo, storm_col, out_t * 0.56);
                emission += vec3(0.24, 0.06, 0.10) * out_t * (0.28 + 0.24 * swirl);
            }
        }
    }
}

// Scheme 2: Silky matte impasto acrylic paint fluid composited directly onto traversable land & bridges
// so rocks, bushes, canopies, rivers, oceans, outposts and VFX always occlude cleanly above it.
// Consumes pre-smoothed ~396x180 fluid_map (RGB = winner-take-all pure pigment, A = silky thickness field)
// with fast 2-tap early-out on empty terrain for 50-60 FPS mobile GLES3 performance.
void apply_thick_paint(vec2 p, vec3 fields, vec3 grain, inout vec3 albedo, inout vec3 emission, inout float roughness, inout float specular, inout float normal_depth) {
    if (!fluid_enabled || fluid_cam_rect.z <= 1.0 || fluid_cam_rect.w <= 1.0) {
        return;
    }
    vec2 fuv = vec2((p.x - fluid_cam_rect.x) / fluid_cam_rect.z, 1.0 - (p.y - fluid_cam_rect.y) / fluid_cam_rect.w);
    if (fuv.x < 0.0 || fuv.x > 1.0 || fuv.y < 0.0 || fuv.y > 1.0) {
        return;
    }

    // Tap 1 & 2: center smooth height + NW-offset shadow caster (85% of pixels early-out right here!).
    vec4 c0 = texture(fluid_map, fuv);
    float h = c0.a;
    float sh_scale = clamp(560.0 / max(fluid_cam_rect.z, 180.0), 0.70, 1.90);
    vec2 sh_uv = fuv + vec2(-fluid_texel.x * 3.15 * sh_scale, -fluid_texel.y * 3.45 * sh_scale);
    float sh_a = texture(fluid_map, sh_uv).a;

    if (h < 0.06 && sh_a < 0.28) {
        return;
    }

    // Crisp, buttery-smooth metaball paint silhouette + grounded SE drop shadow on grass/road/bridge.
    // Shadow onset (0.35) >= paint onset (0.31) mathematically guarantees zero orphan shadows without paint!
    float paint_mask = smoothstep(0.31, 0.45, h);
    float drop_shadow = smoothstep(0.35, 0.68, sh_a) * (1.0 - paint_mask) * 0.36;
    albedo *= (1.0 - drop_shadow);

    if (paint_mask <= 0.004) {
        return;
    }

    // Taps 3..6 (only inside paint): smooth contour gradient (clash-fold already Gaussian-smoothed in fluid_map!).
    vec2 g_step = fluid_texel * (2.05 * clamp(sh_scale * 0.85, 0.85, 1.65));
    float aL = texture(fluid_map, fuv + vec2(-g_step.x, 0.0)).a;
    float aR = texture(fluid_map, fuv + vec2(g_step.x, 0.0)).a;
    float aU = texture(fluid_map, fuv + vec2(0.0, -g_step.y)).a;
    float aD = texture(fluid_map, fuv + vec2(0.0, g_step.y)).a;

    vec3 col = c0.rgb;

    // Smooth 3D cushioned thickness gradient (NW sunlit shoulder, SE sculpted paint thickness wall).
    float gx = (aR - aL);
    float gy = (aD - aU);
    float grad_mag = length(vec2(gx, gy));
    vec2 n_edge = (grad_mag > 0.004) ? (vec2(gx, gy) / grad_mag) : vec2(0.0, 1.0);
    vec2 t_flow = vec2(-n_edge.y, n_edge.x); // tangent flowing smoothly along paint stream contour

    // Clean, buttery matte impasto acrylic brush striations (zero high-frequency rim ripples, calm & tactile).
    float inner_t = smoothstep(0.45, 0.86, h);
    vec2 warp = vec2(
        sin(p.y * 0.095 + fields.r * 5.2 + game_time * 0.30),
        cos(p.x * 0.095 - fields.g * 4.8 - game_time * 0.25)
    );
    vec2 wp = p * 0.165 + warp * 0.95;
    float stream_rib1 = sin(dot(wp, vec2(0.84, 0.54)) * 2.2 + warp.x * 1.9 + fields.r * 5.4);
    float stream_rib2 = cos(dot(wp, vec2(-0.48, 0.88)) * 2.5 - warp.y * 1.7 + fields.g * 4.9);
    float edge_swirl = sin(dot(wp, t_flow) * 1.35 + fields.b * 4.2);
    float ridge_val = mix(mix(stream_rib1, stream_rib2, 0.45), edge_swirl, smoothstep(0.04, 0.28, grad_mag) * 0.52);
    // Keep interior brush strokes crisp and subtle, fading smoothly into the clean rounded outer cushion.
    float ridge_lit = clamp(ridge_val * 0.55 + (stream_rib1 - stream_rib2) * 0.22, -1.0, 1.0) * inner_t;

    // Sculpted single-crest cushion bevel & directional lighting from upper-left (-0.64, -0.76).
    float rim_zone = 1.0 - smoothstep(0.42, 0.86, h);
    float bevel_lit = clamp((-gx * 0.64 - gy * 0.76) * 2.5, -1.0, 1.0);
    float fine_canvas = (grain.r - 0.78) * 0.045;

    // Adaptive relief for pale pigments (ivory/white) so impasto folds stay creamy & distinct instead of flat white.
    float col_luma = dot(col, vec3(0.2126, 0.7152, 0.0722));
    float pale_factor = smoothstep(0.62, 0.90, col_luma);
    float relief_amp = mix(0.135, 0.195, pale_factor);

    // Build creamy matte thick-paint pigment (zero glossy shine, rich shaded rim wall, clean pushed seams).
    vec3 deep_hue = mix(col * 0.46, col * vec3(0.56, 0.52, 0.47), pale_factor * 0.65);
    vec3 highlight_hue = mix(col * 1.15 + vec3(0.06), col * 1.05 + vec3(0.03), pale_factor);

    vec3 paint = col * (0.95 + ridge_lit * relief_amp + fine_canvas);
    // Smooth sunlit NW cushion shoulder + rich shaded SE paint thickness wall (zero concentric jagged rings)
    paint = mix(paint, highlight_hue, clamp(max(0.0, bevel_lit) * (0.22 + 0.48 * rim_zone), 0.0, 0.54));
    paint = mix(paint, deep_hue, clamp(max(0.0, -bevel_lit) * (0.34 + 0.46 * rim_zone) + rim_zone * 0.18, 0.0, 0.68));

    // Balanced daylight + restrained shadow-floor emission: lets DirectionalLight3D sculpt volume naturally
    // while keeping all 10 factions crisp even inside deep canopy/boulder shadows (< Bloom 1.38).
    vec3 paint_albedo = clamp(paint * mix(0.84, 0.75, pale_factor), vec3(0.02), vec3(0.92));
    vec3 paint_emit = clamp(paint * mix(0.28, 0.18, pale_factor), vec3(0.0), vec3(0.44));

    albedo = mix(albedo, paint_albedo, paint_mask);
    emission = mix(emission, paint_emit, paint_mask);
    roughness = mix(roughness, 0.86, paint_mask);
    specular = mix(specular, 0.04, paint_mask);
    normal_depth = mix(normal_depth, 0.03, paint_mask);
}

void vertex() {
    vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
    if (foliage && !reference_190) {
        float crown_lift = smoothstep(5.0, 26.0, wp.y);
        float phase = game_time * 1.4 + wp.x * 0.037 + wp.z * 0.029;
        float gust = sin(phase) * 0.65 + sin(phase * 1.85 + wp.x * 0.017) * 0.35;
        VERTEX.x += gust * 0.26 * crown_lift;
        VERTEX.z += cos(phase * 0.85) * 0.16 * crown_lift;
        wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
    }
    world_pos = wp;
    world_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

void fragment() {
    vec2 p = vec2(world_pos.x, -world_pos.z);
    float rough = UV2.x;
    vec3 base = COLOR.rgb;
    if (reference_190) {
        if (!foliage && rough > 0.935) base = vec3(0.48514994, 0.55201140, 0.36625260);
        ALBEDO = base * vec3(0.60, 0.66, 0.70);
        ROUGHNESS = foliage ? 0.85 : 0.90;
        SPECULAR = 0.5;
    } else {
        vec2 island_uv = clamp(p / vec2(3264.0, 2048.0), vec2(0.0), vec2(1.0));
        vec3 env = texture(island_env, island_uv).rgb;
        vec3 grain = texture(chalk_soil, p / 175.0).rgb;
        vec3 fields = texture(material_fields, p / 260.0).rgb;
        vec3 zones = texture(terrain_zones, island_uv).rgb;
        float ao = mix(0.76, 1.08, env.b);

        if (foliage) {
            vec3 leaf = texture(broadleaf, UV).rgb;
            float sun_lit = clamp(dot(normalize(world_normal), normalize(vec3(0.48, 0.80, 0.36))), 0.0, 1.0);
            float micro = (fields.r - 0.5) * 0.08 + (fields.g - 0.5) * 0.06;
            vec3 canopy_dark = vec3(0.11, 0.22, 0.13);
            vec3 canopy_sun = vec3(0.32, 0.44, 0.20);
            vec3 leaf_tint = mix(canopy_dark, canopy_sun, smoothstep(0.16, 0.90, sun_lit));
            base = mix(COLOR.rgb * vec3(0.72, 0.88, 0.62), leaf * leaf_tint * 1.38, 0.80);
            base += vec3(0.03, 0.05, 0.015) * smoothstep(0.68, 1.0, sun_lit) + vec3(micro * 0.5, micro * 0.8, micro * 0.3);
            base *= mix(0.84, 1.05, env.b);
            vec3 f_albedo = clamp(base, vec3(0.02), vec3(0.92));
            vec3 f_emit = vec3(0.0);
            apply_tactical_atmosphere(p, island_uv, fields, f_albedo, f_emit);
            ROUGHNESS = 0.86;
            SPECULAR = 0.14;
            ALBEDO = f_albedo;
            EMISSION = f_emit;
        } else if (rough > 0.935) {
            // Smooth, low-noise velvet diorama meadow & calm earth roads so bright liquid armies stay crisp focal points.
            float tone = dot(grain, vec3(0.2126, 0.7152, 0.0722)) - 0.78;
            float micro_var = tone * 0.065 + (fields.b - 0.5) * 0.024;

            vec3 meadow_lush = vec3(0.245, 0.345, 0.195);
            vec3 meadow_warm = vec3(0.295, 0.378, 0.212);
            vec3 meadow_deep = vec3(0.205, 0.295, 0.172);
            vec3 grass = mix(meadow_lush, meadow_warm, smoothstep(0.22, 0.82, fields.r * 0.55 + fields.g * 0.45) * 0.65);
            grass = mix(grass, meadow_deep, zones.g * 0.44 + smoothstep(0.60, 0.92, fields.b) * 0.08);
            grass += vec3(micro_var * 0.62, micro_var * 0.78, micro_var * 0.45);

            // Restrained warm golden beach wrapping coast & coves without blowing out.
            float beach_noise = (fields.r - 0.5) * 0.12 + (fields.b - 0.5) * 0.06;
            float beach_band = 1.0 - smoothstep(0.08, 0.34, env.g + beach_noise);
            float height_beach = 1.0 - smoothstep(3.0, 4.9, world_pos.y + beach_noise * 2.2);
            float sand_mask = clamp(max(beach_band, height_beach * 0.82), 0.0, 1.0);
            float wet_mask = 1.0 - smoothstep(-0.8, 3.2, world_pos.y);

            vec3 sand_dry = vec3(0.47, 0.42, 0.32) + vec3(micro_var * 0.65);
            vec3 sand_wet = vec3(0.30, 0.27, 0.21) + vec3(micro_var * 0.40);
            vec3 sand = mix(sand_dry, sand_wet, wet_mask);

            // Warm weathered earth/limestone paths — subtle fine-grain compacted gravel avoids blurry close-up muddiness.
            float road_edge = smoothstep(0.14, 0.82, zones.r + (fields.g - 0.5) * 0.14);
            float fine_grit = (texture(chalk_soil, p / 52.0).g - 0.78) * 0.068;
            vec3 road_col = vec3(0.40, 0.365, 0.30) + vec3(tone * 0.075 + fine_grit + (fields.b - 0.5) * 0.03);
            vec3 bank_col = vec3(0.22, 0.305, 0.225) + vec3(micro_var * 0.5);

            vec3 ground = mix(grass, road_col, road_edge * 0.85);
            ground = mix(ground, bank_col, zones.b * 0.48 * (1.0 - road_edge * 0.7));
            ground = mix(ground, sand, sand_mask * (1.0 - zones.b * 0.55));
            ground *= ao;

            vec3 n_grass = texture(meadow_normal, p / 130.0).rgb;
            vec3 n_stone = texture(limestone_normal, p / 92.0).rgb;
            vec3 emit_col = vec3(0.0);
            float n_depth = mix(mix(0.20, 0.34, road_edge), 0.16, wet_mask);
            float r_val = mix(0.95, 0.58, wet_mask);
            float s_val = mix(0.06, 0.24, wet_mask);
            vec3 final_albedo = clamp(ground, vec3(0.02), vec3(0.90));
            apply_thick_paint(p, fields, grain, final_albedo, emit_col, r_val, s_val, n_depth);
            apply_tactical_atmosphere(p, island_uv, fields, final_albedo, emit_col);
            NORMAL_MAP = mix(n_grass, n_stone, max(road_edge * 0.72, sand_mask * 0.42));
            NORMAL_MAP_DEPTH = n_depth;
            ROUGHNESS = r_val;
            SPECULAR = s_val;
            ALBEDO = final_albedo;
            EMISSION = emit_col;
        } else if (rough < 0.81) {
            // Sculpted weathered limestone boulders with crisp cracks, shaded bevels and mossy crevices.
            float detail = (dot(grain, vec3(0.333)) - 0.78) * 0.16 + (fields.b - 0.5) * 0.09;
            float crack = smoothstep(0.35, 0.65, fields.r * fields.g * 1.8);
            float top_lit = smoothstep(0.42, 0.94, world_normal.y);
            vec3 rock_side = vec3(0.28, 0.31, 0.30);
            vec3 rock_top = vec3(0.40, 0.42, 0.38);
            base = mix(rock_side, rock_top, top_lit) + vec3(detail) - vec3(crack * 0.055);
            float side = 1.0 - smoothstep(0.30, 0.85, world_normal.y);
            base = mix(base, vec3(0.18, 0.27, 0.16), (zones.g * 0.6 + fields.g * 0.4) * side * 0.48);
            base *= mix(0.80, 1.06, env.b);
            vec3 r_albedo = clamp(base, vec3(0.02), vec3(0.88));
            vec3 r_emit = vec3(0.0);
            apply_tactical_atmosphere(p, island_uv, fields, r_albedo, r_emit);
            NORMAL_MAP = texture(limestone_normal, p / 68.0).rgb;
            NORMAL_MAP_DEPTH = 0.82;
            ROUGHNESS = 0.88;
            SPECULAR = 0.14;
            ALBEDO = r_albedo;
            EMISSION = r_emit;
        } else if (rough < 0.86) {
            // Warm weathered timber bridges (river corridor x=1720..2360 carries crossing paint cleanly;
            // ancient fallen stone/timber ruins outside the river corridor stay strictly above paint!).
            float plank = sin(p.x * 1.1 + grain.r * 3.5) * 0.028 + (grain.r - 0.78) * 0.10;
            vec3 final_albedo = clamp(vec3(0.42, 0.35, 0.26) + vec3(plank), vec3(0.02), vec3(0.88));
            vec3 emit_col = vec3(0.0);
            float n_depth = 0.38;
            float r_val = 0.86;
            float s_val = 0.12;
            if (p.x > 1720.0 && p.x < 2360.0) {
                apply_thick_paint(p, fields, grain, final_albedo, emit_col, r_val, s_val, n_depth);
            }
            apply_tactical_atmosphere(p, island_uv, fields, final_albedo, emit_col);
            NORMAL_MAP = texture(limestone_normal, p / 55.0).rgb;
            NORMAL_MAP_DEPTH = n_depth;
            ROUGHNESS = r_val;
            SPECULAR = s_val;
            ALBEDO = final_albedo;
            EMISSION = emit_col;
        } else if (rough < 0.90) {
            // Carved pale stone ruins.
            base = vec3(0.41, 0.40, 0.35) + vec3((grain.r - 0.78) * 0.11);
            base *= ao;
            vec3 s_albedo = clamp(base, vec3(0.02), vec3(0.88));
            vec3 s_emit = vec3(0.0);
            apply_tactical_atmosphere(p, island_uv, fields, s_albedo, s_emit);
            NORMAL_MAP = texture(limestone_normal, p / 70.0).rgb;
            NORMAL_MAP_DEPTH = 0.58;
            ROUGHNESS = 0.89;
            SPECULAR = 0.12;
            ALBEDO = s_albedo;
            EMISSION = s_emit;
        } else {
            base = vec3(0.22, 0.17, 0.11) + vec3((grain.r - 0.78) * 0.06);
            vec3 t_albedo = clamp(base, vec3(0.02), vec3(0.88));
            vec3 t_emit = vec3(0.0);
            apply_tactical_atmosphere(p, island_uv, fields, t_albedo, t_emit);
            ROUGHNESS = 0.93;
            SPECULAR = 0.07;
            ALBEDO = t_albedo;
            EMISSION = t_emit;
        }
    }
}
