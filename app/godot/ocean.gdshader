shader_type spatial;
render_mode cull_disabled, shadows_disabled;
// Procedural coastal ocean: deep sapphire to clear turquoise shallows + crisp organic shoreline surf foam.
uniform float game_time = 0.0;
uniform bool reference_190 = false;
uniform sampler2D island_env : filter_linear_mipmap, repeat_disable;
uniform sampler2D material_fields : filter_linear_mipmap, repeat_enable;

varying vec3 world_pos;

void vertex() {
    world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
    vec2 p = vec2(world_pos.x, -world_pos.z);
    vec2 uv = p / vec2(3264.0, 2048.0);
    vec2 clamped = clamp(uv, vec2(0.002), vec2(0.998));
    vec2 out_dist = max(vec2(0.0), max(vec2(0.0) - uv, uv - vec2(1.0))) * vec2(3264.0, 2048.0);
    float extra_sea = length(out_dist) / 260.0;
    float sea_dist = clamp(texture(island_env, clamped).r + extra_sea, 0.0, 1.0);

    vec2 drift1 = p / 330.0 + vec2(game_time * 0.020, -game_time * 0.014);
    vec2 drift2 = p / 145.0 + vec2(-game_time * 0.016, game_time * 0.024);
    vec3 f1 = texture(material_fields, drift1).rgb;
    vec3 f2 = texture(material_fields, drift2).rgb;
    float warp = (f1.r - 0.5) * 0.036 + (f2.g - 0.5) * 0.020;
    float d = clamp(sea_dist + warp, 0.0, 1.0);

    if (reference_190) {
        ALBEDO = vec3(0.14, 0.19, 0.18);
        ROUGHNESS = 0.85;
        SPECULAR = 0.1;
    } else {
        vec3 deep_col = vec3(0.048, 0.172, 0.242);
        vec3 mid_col = vec3(0.088, 0.285, 0.362);
        vec3 shallow_col = vec3(0.175, 0.435, 0.455);

        vec3 water = mix(shallow_col, mid_col, smoothstep(0.035, 0.34, d));
        water = mix(water, deep_col, smoothstep(0.30, 0.85, d));

        // Gentle turquoise sunlit caustics in clear coastal shallows (non-clipping).
        float caustic = pow(clamp(f1.g * f2.r * 1.75, 0.0, 1.0), 3.2) * (1.0 - smoothstep(0.05, 0.34, d));
        water += vec3(0.08, 0.14, 0.14) * caustic * 0.42;

        // Crisp, slender dual-line shoreline surf waves lapping around island and offshore rocks.
        float wave_band = 1.0 - smoothstep(0.015, 0.115, d);
        float swell1 = sin(d * 84.0 + game_time * 2.0 + f1.b * 4.5);
        float swell2 = sin(d * 130.0 + game_time * 2.6 - f2.b * 3.8);
        float crest1 = smoothstep(0.72, 0.95, swell1) * wave_band * (0.45 + 0.55 * f2.r);
        float crest2 = smoothstep(0.78, 0.97, swell2) * (1.0 - smoothstep(0.01, 0.075, d)) * 0.62;
        float shore_hug = (1.0 - smoothstep(0.0, 0.024, d)) * (0.58 + 0.42 * sin(game_time * 1.8 + p.x * 0.055 + p.y * 0.045));
        float foam = clamp(crest1 * 0.68 + crest2 * 0.52 + shore_hug * 0.78, 0.0, 1.0);

        // Open ocean gentle wave glint.
        float open_w1 = sin(p.x * 0.024 + p.y * 0.017 + game_time * 1.2 + f1.r * 2.2) * 0.5 + 0.5;
        float open_w2 = sin(-p.x * 0.019 + p.y * 0.031 + game_time * 1.5 + f2.g * 2.0) * 0.5 + 0.5;
        float shimmer = pow(open_w1 * open_w2, 4.5) * smoothstep(0.10, 0.45, d);
        water += vec3(0.06, 0.10, 0.12) * shimmer * 0.48;

        vec3 foam_col = vec3(0.76, 0.87, 0.87);
        ALBEDO = mix(water, foam_col, foam * 0.76);
        ROUGHNESS = mix(0.28, 0.72, foam);
        SPECULAR = mix(0.42, 0.10, foam);

        float nx = cos(p.x * 0.028 + game_time * 1.25 + f1.r * 3.0) * 0.05 + cos(p.y * 0.042 - game_time * 1.55) * 0.036;
        float ny = sin(p.y * 0.032 + game_time * 1.4 + f2.g * 3.0) * 0.05 + sin(p.x * 0.038 + game_time * 1.1) * 0.036;
        NORMAL_MAP = vec3(0.5 + nx * (1.0 - foam * 0.65), 0.5 + ny * (1.0 - foam * 0.65), 1.0);
    }
}
