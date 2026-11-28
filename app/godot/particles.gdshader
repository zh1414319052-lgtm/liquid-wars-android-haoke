shader_type spatial;
render_mode unshaded, cull_disabled, depth_prepass_alpha;
// Translucent jewel-like glossy liquid droplets: clean core color (free of atlas dark gutter),
// luminous saturation across all 10 factions (including ivory & low-HP units), crisp specular bead.
uniform bool reference_190 = false;
uniform float display_scale = 0.75;
uniform sampler2D classic_atlas : source_color, filter_linear_mipmap, repeat_disable;
#include "res://expedition_palette.gdshaderinc"

varying vec4 tint;
varying vec4 palette;

void vertex() {
    VERTEX *= display_scale;
    tint = COLOR;
    palette = expedition_palette(floor(COLOR.a * 16.0 + 0.001));
}

void fragment() {
    vec2 cell = vec2(mod(palette.x, 4.0), floor(palette.x / 4.0));
    float vis_a = clamp(fract(tint.a * 16.0) / 0.32, 0.0, 1.0);

    if (reference_190) {
        vec2 footprint = max(abs(dFdx(UV)), abs(dFdy(UV))) * 64.0;
        float lod = clamp(log2(max(max(footprint.x, footprint.y), 1.0)), 0.0, 4.0);
        vec4 tex = textureLod(classic_atlas, (UV + cell) / 4.0, lod);
        ALBEDO = tex.rgb * tint.rgb * palette.yzw;
        ALPHA = tex.a * vis_a;
    } else {
        // Sample the pure center of each 64px atlas cell so mipmapping never bleeds the dark grey outer gutter
        // into the droplet body (keeps all 10 factions vivid and eliminates dirty grey mesh noise at wide zoom).
        vec3 core_atlas = textureLod(classic_atlas, (vec2(0.5, 0.5) + cell) / 4.0, 2.0).rgb;

        // Detect C++ special status tints while lifting normal low-HP darkening floor so scattered
        // wounded units still clearly show their faction hue instead of turning into dark grey specks.
        float is_freeze = smoothstep(0.28, 0.48, tint.b - tint.r);
        float is_invinc = smoothstep(0.22, 0.36, tint.r - tint.b) * smoothstep(0.85, 0.98, tint.r);
        float is_phase = smoothstep(0.10, 0.22, tint.b - tint.g) * (1.0 - is_freeze);
        float has_status = clamp(is_freeze + is_invinc + is_phase, 0.0, 1.0);

        float hp_luma = clamp(dot(tint.rgb, vec3(0.3333)), 0.0, 1.0);
        vec3 health_mod = vec3(mix(0.76, 1.06, hp_luma));
        vec3 state_mod = mix(health_mod, tint.rgb * 1.08, has_status);

        vec3 base_col = core_atlas * palette.yzw * state_mod;
        float lum = dot(base_col, vec3(0.2126, 0.7152, 0.0722));
        // Vivid jewel chroma boost without distorting neutral ivory/white teams.
        vec3 vivid = clamp(mix(vec3(lum), base_col, 1.24), vec3(0.0), vec3(1.15));

        // Plump procedural droplet silhouette filling the legal quad cleanly (soft, anti-aliased edge).
        vec2 p = (UV - vec2(0.5)) * 2.0;
        float r2 = dot(p, p);
        float r = sqrt(r2);
        // Slightly fuller radius (0.90) replaces the old dark grey gutter with lush liquid volume.
        float drop_alpha = (1.0 - smoothstep(0.76, 0.98, r)) * vis_a;

        // Pseudo-spherical glass/liquid shading: luminous top-left dome, colored translucent rim (never black/grey).
        vec2 sd = p / 0.92;
        float sr2 = min(dot(sd, sd), 0.98);
        vec3 n = normalize(vec3(sd.x, sd.y, sqrt(max(0.02, 1.0 - sr2))));
        vec3 l_dir = normalize(vec3(-0.42, -0.46, 0.78));
        vec3 h_dir = normalize(l_dir + vec3(0.0, 0.0, 1.0));
        float ndotl = clamp(dot(n, l_dir), 0.0, 1.0);
        float dome = 0.88 + 0.24 * ndotl;

        // Crisp glossy wet highlight bead on upper-left shoulder + subtle lower-right translucent bounce.
        float spec = pow(clamp(dot(n, h_dir), 0.0, 1.0), 34.0) * (1.0 - smoothstep(0.68, 0.92, r));
        float bounce = smoothstep(0.15, 0.85, dot(sd, vec2(0.45, 0.50))) * smoothstep(0.30, 0.82, r) * 0.16;

        // Colored deep-hue rim gives clean unit separation without muddy black/grey outlines.
        float edge_shade = mix(1.0, 0.66, smoothstep(0.60, 0.92, r));
        vec3 liquid = vivid * dome * edge_shade;
        liquid += vivid * bounce;
        liquid += mix(vec3(1.0), vivid + vec3(0.32), 0.22) * spec * 0.82;

        // Distinct crystalline/radiant reactions for Freeze, Invincible, and Phase states.
        float rim = pow(clamp(1.0 - n.z, 0.0, 1.0), 2.2) * (1.0 - smoothstep(0.75, 0.96, r));
        liquid = mix(liquid, vec3(0.66, 0.94, 1.22), is_freeze * (0.42 + spec * 0.45 + rim * 0.45));
        liquid += vec3(0.65, 0.52, 0.14) * is_invinc * (0.35 + spec * 0.5 + rim * 0.45);
        liquid += vec3(0.38, 0.22, 0.72) * is_phase * (0.35 + rim * 0.55);

        // Calibrated for ACES + exposure 0.90: bright, clear focal color while staying below Bloom threshold (1.38)
        // except on pinpoint wet highlights and active status effects.
        ALBEDO = liquid * 1.12;
        ALPHA = drop_alpha;
    }
}
