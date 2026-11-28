shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
// Swirling HDR violet-gold gravity filaments pulling affected particles into the black hole.
uniform int affected_mask = 0;
uniform vec2 gravity_center = vec2(1632.0, -1024.0);
uniform float pixel_world = 0.2;
uniform float game_time = 0.0;

varying float visible_alpha;
varying float seed_phase;

void vertex() {
    int seat = int(floor(COLOR.a * 16.0 + 0.001));
    visible_alpha = ((affected_mask & (1 << seat)) != 0) ? clamp(fract(COLOR.a * 16.0) / 0.32, 0.0, 1.0) : 0.0;
    vec3 origin = MODEL_MATRIX[3].xyz;
    vec2 delta = gravity_center - origin.xz;
    float dist = length(delta);
    vec2 forward = delta / max(dist, 0.001);
    vec2 side = vec2(-forward.y, forward.x);
    seed_phase = fract(origin.x * 0.17 + origin.z * 0.31);
    float strand = min(dist, 4.4 + seed_phase * 2.8);
    // Subtle spiral curl toward the singularity as particles approach.
    float swirl = sin(UV.y * 3.14159) * (0.45 + 0.35 * sin(game_time * 4.0 + seed_phase * 6.283)) * clamp(160.0 / max(dist, 24.0), 0.25, 1.35);
    vec2 offset = forward * UV.y * strand + side * ((UV.x - 0.5) * pixel_world * 1.20 + swirl);
    POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(origin + vec3(offset.x, 0.08, offset.y), 1.0);
}

void fragment() {
    float edge = 1.0 - smoothstep(0.14, 0.5, abs(UV.x - 0.5));
    float pulse = 0.65 + 0.35 * sin(UV.y * 9.0 - game_time * 7.5 + seed_phase * 6.283);
    vec3 violet = vec3(0.62, 0.30, 1.05);
    vec3 gold = vec3(1.08, 0.78, 0.38);
    ALBEDO = mix(violet, gold, UV.y * 0.45 * pulse) * 1.12;
    ALPHA = visible_alpha * edge * mix(0.62, 0.05, UV.y) * pulse;
}
