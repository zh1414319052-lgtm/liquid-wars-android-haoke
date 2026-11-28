shader_type spatial;
render_mode cull_disabled;
// Harmonized flowing river matching refined coastal shallow palette, fine bank foam and soft bridge shadows.
uniform float game_time = 0.0;
uniform bool reference_190 = false;
uniform sampler2D terrain_zones : filter_linear_mipmap, repeat_disable;
uniform sampler2D material_fields : filter_linear_mipmap, repeat_enable;

varying vec3 world_pos;

void vertex() {
    world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
    float across = UV.x;
    float along = UV.y;
    vec2 p = vec2(world_pos.x, -world_pos.z);
    vec2 island_uv = clamp(p / vec2(3264.0, 2048.0), vec2(0.0), vec2(1.0));

    float wave = along * 2.8 + game_time * 1.85 + 0.28 * sin(along * 0.65) + across * 0.24;
    float fine = along * 5.6 + game_time * 2.4 + 0.75 * sin(across * 2.1);
    float edge = smoothstep(0.52, 1.48, abs(across));
    float bank_foam = smoothstep(1.18, 1.52, abs(across)) * (0.48 + 0.52 * sin(along * 4.8 + game_time * 2.1));
    float crest = pow(max(0.0, sin(wave)), 12.0);
    float streak = pow(max(0.0, sin(fine)), 18.0);

    if (reference_190) {
        ALBEDO = mix(vec3(0.075, 0.26, 0.255), vec3(0.22, 0.40, 0.32), edge);
        ALBEDO += vec3(0.10, 0.14, 0.12) * (crest * 0.55 + streak * 0.22);
        ROUGHNESS = 0.43;
        SPECULAR = 0.26;
    } else {
        vec3 fields = texture(material_fields, p / 160.0 + vec2(0.0, game_time * 0.055)).rgb;
        float bridge_mask = smoothstep(0.22, 0.68, texture(terrain_zones, island_uv).r);

        vec3 deep_mid = vec3(0.088, 0.295, 0.372);
        vec3 shallow_edge = vec3(0.185, 0.445, 0.460);
        vec3 water = mix(deep_mid, shallow_edge, edge);
        water += vec3(0.10, 0.16, 0.16) * (crest * 0.45 + streak * 0.24 + fields.r * 0.06);
        water = mix(water, vec3(0.75, 0.87, 0.87), bank_foam * 0.34);
        water *= mix(1.0, 0.60, bridge_mask);

        ALBEDO = water;
        ROUGHNESS = mix(0.27, 0.54, bank_foam * 0.45);
        SPECULAR = 0.40 * (1.0 - bridge_mask * 0.65);
    }
    NORMAL_MAP = vec3(
        0.5 + cos(across * 2.7 + along * 0.3 - game_time * 0.55) * 0.055,
        0.5 + cos(wave) * 0.07,
        1.0
    );
}
