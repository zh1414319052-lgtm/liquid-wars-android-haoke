shader_type spatial;
render_mode unshaded, cull_disabled;
// Offscreen fluid-field height-cone emitter for Scheme 2 (Matte Thick-Paint Coalesced Flow).
// Writes pure faction color (RGB) + opaque mask (A=1) with analytic cone depth (DEPTH)
// so same-team units merge seamlessly into smooth paint sheets while opposing teams form
// razor-sharp Voronoi clash fronts with zero muddy color bleeding.
uniform float blob_scale = 3.4;
uniform sampler2D classic_atlas : source_color, filter_linear_mipmap, repeat_disable;
#include "res://expedition_palette.gdshaderinc"

varying vec3 paint_col;
varying float vis_alpha;

void vertex() {
    VERTEX.xz *= blob_scale;
    vec4 pal = expedition_palette(floor(COLOR.a * 16.0 + 0.001));
    vec2 cell = vec2(mod(pal.x, 4.0), floor(pal.x / 4.0));
    // Pure center sample of the 64px atlas cell (zero dark outer gutter bleed).
    vec3 core_atlas = textureLod(classic_atlas, (vec2(0.5, 0.5) + cell) / 4.0, 2.0).rgb;

    float is_freeze = smoothstep(0.28, 0.48, COLOR.b - COLOR.r);
    float is_invinc = smoothstep(0.22, 0.36, COLOR.r - COLOR.b) * smoothstep(0.85, 0.98, COLOR.r);
    float is_phase = smoothstep(0.10, 0.22, COLOR.b - COLOR.g) * (1.0 - is_freeze);
    float has_status = clamp(is_freeze + is_invinc + is_phase, 0.0, 1.0);

    // Keep low-HP scattered units clearly readable in rich matte faction pigment (never muddy grey).
    float hp_luma = clamp(dot(COLOR.rgb, vec3(0.3333)), 0.0, 1.0);
    vec3 health_mod = vec3(mix(0.82, 1.03, hp_luma));
    vec3 state_mod = mix(health_mod, COLOR.rgb * 1.06, has_status);

    vec3 base = core_atlas * pal.yzw * state_mod;
    float luma = dot(base, vec3(0.2126, 0.7152, 0.0722));
    // Rich matte acrylic pigment; gently tone ultra-white teams into warm ivory cream so impasto ridges never blow out.
    vec3 vivid = clamp(mix(vec3(luma), base, 1.24), vec3(0.0), vec3(1.0));
    float hi_white = smoothstep(0.76, 0.96, luma);
    vivid = mix(vivid, vivid * vec3(0.92, 0.90, 0.84), hi_white * 0.55);

    // Distinct status tints baked into the thick paint pigment.
    vivid = mix(vivid, vec3(0.42, 0.84, 1.0), is_freeze * 0.58);
    vivid = mix(vivid, vec3(1.0, 0.86, 0.32), is_invinc * 0.55);
    vivid = mix(vivid, vec3(0.68, 0.42, 0.96), is_phase * 0.52);

    paint_col = vivid;
    vis_alpha = clamp(fract(COLOR.a * 16.0) / 0.32, 0.0, 1.0);
}

void fragment() {
    if (vis_alpha < 0.05) {
        discard;
    }
    vec2 p = (UV - vec2(0.5)) * 2.0;
    float r = length(p);
    if (r > 1.0) {
        discard;
    }
    // Analytic 3D cone depth: closest droplet center wins hardware Z-test -> razor-clean opposing fronts!
    DEPTH = FRAGCOORD.z - (1.0 - r) * 0.008;
    ALBEDO = paint_col;
}
