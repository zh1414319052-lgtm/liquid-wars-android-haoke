shader_type canvas_item;
render_mode blend_disabled;
// Pass 2 for Scheme 2 (Silky Thick Matte Paint Flow) running at crisp ~594x270 resolution.
// Uses filter_nearest on raw_map so each tap reads an exact unblended faction pigment from the
// hardware cone-depth pass -> zero false hybrid grey colors at opposing clash seams!
//   A   = silky continuous metaball thickness field (13-tap radial Gaussian -> rounds all grid stairs)
//   RGB = spatial dual-mode winner-take-all pure faction pigment with smooth Gaussian-filtered
//         same-hue clash-fold shading baked right in (eliminates 1-texel staircase artifacts in close view!).
uniform sampler2D raw_map : source_color, filter_nearest, repeat_disable;
uniform vec2 texel_size = vec2(0.001684, 0.003704);
uniform float smooth_radius = 1.25;

void accumulate_sample(vec4 s, float w, inout float h_sum, inout vec3 col_a, inout float w_a, inout vec3 acc_a, inout vec3 col_b, inout float w_b, inout vec3 acc_b) {
    float a = s.a;
    h_sum += a * w;
    if (a < 0.35) {
        return;
    }
    float ew = w * a;
    if (w_a <= 0.0) {
        col_a = s.rgb;
        w_a = ew;
        acc_a = s.rgb * ew;
    } else if (length(s.rgb - col_a) < 0.23) {
        w_a += ew;
        acc_a += s.rgb * ew;
    } else if (w_b <= 0.0) {
        col_b = s.rgb;
        w_b = ew;
        acc_b = s.rgb * ew;
    } else if (length(s.rgb - col_b) < 0.27) {
        w_b += ew;
        acc_b += s.rgb * ew;
    }
}

void fragment() {
    vec2 uv = UV;
    vec2 r1 = texel_size * (1.15 * smooth_radius);
    vec2 r2 = texel_size * (2.35 * smooth_radius);

    float h_sum = 0.0;
    vec3 col_a = vec3(0.0);
    float w_a = 0.0;
    vec3 acc_a = vec3(0.0);
    vec3 col_b = vec3(0.0);
    float w_b = 0.0;
    vec3 acc_b = vec3(0.0);

    // 13-tap circular Gaussian kernel (weights sum to 1.0)
    accumulate_sample(texture(raw_map, uv), 0.16, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);

    // Inner ring (4 taps @ r1, total weight 0.40)
    accumulate_sample(texture(raw_map, uv + vec2(r1.x, 0.0)), 0.10, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);
    accumulate_sample(texture(raw_map, uv + vec2(-r1.x, 0.0)), 0.10, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);
    accumulate_sample(texture(raw_map, uv + vec2(0.0, r1.y)), 0.10, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);
    accumulate_sample(texture(raw_map, uv + vec2(0.0, -r1.y)), 0.10, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);

    // Outer ring (8 taps @ r2, total weight 0.44)
    vec2 d2 = r2 * 0.7071;
    accumulate_sample(texture(raw_map, uv + vec2(r2.x, 0.0)), 0.055, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);
    accumulate_sample(texture(raw_map, uv + vec2(-r2.x, 0.0)), 0.055, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);
    accumulate_sample(texture(raw_map, uv + vec2(0.0, r2.y)), 0.055, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);
    accumulate_sample(texture(raw_map, uv + vec2(0.0, -r2.y)), 0.055, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);
    accumulate_sample(texture(raw_map, uv + vec2(d2.x, d2.y)), 0.055, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);
    accumulate_sample(texture(raw_map, uv + vec2(-d2.x, d2.y)), 0.055, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);
    accumulate_sample(texture(raw_map, uv + vec2(d2.x, -d2.y)), 0.055, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);
    accumulate_sample(texture(raw_map, uv + vec2(-d2.x, -d2.y)), 0.055, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);

    vec3 win_col = vec3(0.0);
    if (w_a > 0.0 || w_b > 0.0) {
        // Strict winner-take-all keeps both pigments 100% pure (zero muddy cross-team mixing).
        win_col = (w_a >= w_b) ? (acc_a / max(w_a, 0.0001)) : (acc_b / max(w_b, 0.0001));
        // Smooth radial clash-fold crease where two opposing paint fronts press against each other.
        float total_w = max(w_a + w_b, 0.0001);
        float clash_balance = clamp(min(w_a, w_b) / total_w * 2.0, 0.0, 1.0);
        float fold_shade = smoothstep(0.18, 0.88, clash_balance);
        win_col *= (1.0 - fold_shade * 0.24);
    }
    COLOR = vec4(win_col, clamp(h_sum, 0.0, 1.0));
}
