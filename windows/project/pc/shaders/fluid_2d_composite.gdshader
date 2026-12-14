shader_type canvas_item;
// PC 2D GPU Anodized Liquid Chrome Mercury Shader (Pass 2 — 05 镜面液态水银):
// Combines crisp Pass-1 droplet surface tension with Pass-1.5 broad 3D convex dome heightfield
// to produce hyper-reflective anodized chrome emerald / 24K molten liquid gold / T-1000 silver
// reflections with deep horizon mirror valleys, bright curved studio softbox highlights,
// Fresnel metallic rims, floating ground shadows, and white-hot molten impact seams.

uniform sampler2D raw_fluid : source_color, filter_linear, repeat_disable;
uniform sampler2D dome_fluid : filter_linear, repeat_disable;
uniform vec2 texel_size = vec2(0.000625, 0.001111);
uniform float smooth_radius = 1.15;
uniform float sim_time = 0.0;

void acc_tap(vec4 s, float w, inout float h_sum, inout vec3 col_a, inout float w_a, inout vec3 acc_a, inout vec3 col_b, inout float w_b, inout vec3 acc_b) {
	float a = s.a;
	h_sum += a * w;
	if (a < 0.10) {
		return;
	}
	vec3 rgb = s.rgb / max(a, 0.001);
	float ew = w * a;
	if (w_a <= 0.0) {
		col_a = rgb;
		w_a = ew;
		acc_a = rgb * ew;
	} else if (length(rgb - col_a) < 0.34) {
		w_a += ew;
		acc_a += rgb * ew;
	} else if (w_b <= 0.0) {
		col_b = rgb;
		w_b = ew;
		acc_b = rgb * ew;
	} else if (length(rgb - col_b) < 0.38) {
		w_b += ew;
		acc_b += rgb * ew;
	}
}

void fragment() {
	vec2 uv = UV;
	vec2 r1 = texel_size * (1.15 * smooth_radius);
	vec2 r2 = texel_size * (2.25 * smooth_radius);

	// Ground contact drop shadow offset bottom-right so metallic mercury visibly floats with thickness
	vec2 sh_uv = uv - texel_size * vec2(3.4, 4.0);
	float shadow_raw = texture(raw_fluid, sh_uv).a;
	float shadow_mid = texture(dome_fluid, sh_uv).g;
	float shadow_density = max(shadow_raw, shadow_mid * 0.82);

	float h_sum = 0.0;
	vec3 col_a = vec3(0.0);
	float w_a = 0.0;
	vec3 acc_a = vec3(0.0);
	vec3 col_b = vec3(0.0);
	float w_b = 0.0;
	vec3 acc_b = vec3(0.0);

	// 13-tap tight circular surface-tension kernel (keeps scalloped beads & lone mercury droplets crisp!)
	acc_tap(texture(raw_fluid, uv), 0.22, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);

	acc_tap(texture(raw_fluid, uv + vec2(r1.x, 0.0)), 0.10, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);
	acc_tap(texture(raw_fluid, uv - vec2(r1.x, 0.0)), 0.10, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);
	acc_tap(texture(raw_fluid, uv + vec2(0.0, r1.y)), 0.10, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);
	acc_tap(texture(raw_fluid, uv - vec2(0.0, r1.y)), 0.10, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);

	vec2 d2 = r2 * 0.7071;
	acc_tap(texture(raw_fluid, uv + vec2(r2.x, 0.0)), 0.0475, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);
	acc_tap(texture(raw_fluid, uv - vec2(r2.x, 0.0)), 0.0475, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);
	acc_tap(texture(raw_fluid, uv + vec2(0.0, r2.y)), 0.0475, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);
	acc_tap(texture(raw_fluid, uv - vec2(0.0, r2.y)), 0.0475, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);
	acc_tap(texture(raw_fluid, uv + vec2(d2.x, d2.y)), 0.0475, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);
	acc_tap(texture(raw_fluid, uv + vec2(-d2.x, d2.y)), 0.0475, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);
	acc_tap(texture(raw_fluid, uv + vec2(d2.x, -d2.y)), 0.0475, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);
	acc_tap(texture(raw_fluid, uv + vec2(-d2.x, -d2.y)), 0.0475, h_sum, col_a, w_a, acc_a, col_b, w_b, acc_b);

	// Razor-clean liquid surface-tension cutoff
	float body_mask = smoothstep(0.17, 0.31, h_sum);
	if (body_mask < 0.01) {
		if (shadow_density > 0.14) {
			float sh_a = smoothstep(0.14, 0.62, shadow_density) * 0.48;
			COLOR = vec4(0.008, 0.022, 0.036, sh_a);
		} else {
			COLOR = vec4(0.0);
		}
	} else {
		vec3 raw_pigment = (w_a >= w_b) ? (acc_a / max(w_a, 0.0001)) : (acc_b / max(w_b, 0.0001));
		float max_c = max(raw_pigment.r, max(raw_pigment.g, raw_pigment.b));
		float min_c = min(raw_pigment.r, min(raw_pigment.g, raw_pigment.b));
		float sat = max_c - min_c;
		float luma = dot(raw_pigment, vec3(0.2126, 0.7152, 0.0722));
		// Boost metallic chroma richly while keeping white team pure silver-mercury
		vec3 pigment = clamp(mix(vec3(luma), raw_pigment, sat > 0.14 ? 1.24 : 1.0), vec3(0.0), vec3(1.0));
		// Warm 24K liquid-gold bias specifically when yellow team is detected (high R & G, low B)
		float is_gold = clamp((pigment.r - pigment.b) * (pigment.g - pigment.b) * 1.4, 0.0, 1.0) * smoothstep(0.55, 0.85, pigment.g);
		// Keep HP brightness cue subtle so full HP gleams brighter while damaged units look darker molten ore
		float hp_luster = clamp(0.68 + 0.42 * max_c, 0.65, 1.12);

		// Opposing front clash detection (zero muddy blending between colliding metallic armies)
		float total_w = max(w_a + w_b, 0.0001);
		float clash_bal = clamp(min(w_a, w_b) / total_w * 2.0, 0.0, 1.0);
		float clash_seam = smoothstep(0.16, 0.82, clash_bal);

		// Multi-scale 3D curved liquid-metal normal reconstruction:
		// 1. Tight droplet/scallop perimeter slope (raw_fluid)
		vec2 sf = texel_size * 1.45;
		float fl = texture(raw_fluid, uv - vec2(sf.x, 0.0)).a;
		float fr = texture(raw_fluid, uv + vec2(sf.x, 0.0)).a;
		float fu = texture(raw_fluid, uv - vec2(0.0, sf.y)).a;
		float fd = texture(raw_fluid, uv + vec2(0.0, sf.y)).a;
		vec2 g_fine = vec2(fl - fr, fu - fd);

		// 2. Medium fluid swell gradient (dome_fluid.g)
		vec2 sm = texel_size * 2.8;
		float ml = texture(dome_fluid, uv - vec2(sm.x, 0.0)).g;
		float mr = texture(dome_fluid, uv + vec2(sm.x, 0.0)).g;
		float mu = texture(dome_fluid, uv - vec2(0.0, sm.y)).g;
		float md = texture(dome_fluid, uv + vec2(0.0, sm.y)).g;
		vec2 g_mid = vec2(ml - mr, mu - md);

		// 3. Broad continuous pillow-dome slope (dome_fluid.r) — eliminates flat plateau across thick pools!
		vec2 sb = texel_size * 5.2;
		float bl = texture(dome_fluid, uv - vec2(sb.x, 0.0)).r;
		float br = texture(dome_fluid, uv + vec2(sb.x, 0.0)).r;
		float bu = texture(dome_fluid, uv - vec2(0.0, sb.y)).r;
		float bd = texture(dome_fluid, uv + vec2(0.0, sb.y)).r;
		vec2 g_broad = vec2(bl - br, bu - bd);

		// KEY FIX: Confine high-frequency raw dot gradient strictly to the outer meniscus rim!
		// Eliminates jagged black flickering scribbles inside moving streams while keeping outer beads razor-crisp.
		float rim_zone = 1.0 - smoothstep(0.24, 0.56, h_sum);
		float interior_zone = smoothstep(0.26, 0.68, h_sum);

		// Living multi-wave liquid mercury surface ripples gliding continuously across the pool interior!
		float w_phase_a = uv.x * 52.0 + uv.y * 30.0 - sim_time * 3.6;
		float w_phase_b = uv.x * 28.0 - uv.y * 46.0 + sim_time * 2.5;
		float w_phase_c = uv.x * 19.0 + uv.y * 23.0 + sim_time * 1.9;
		vec2 g_wave = vec2(
			sin(w_phase_a) * 0.095 + cos(w_phase_b) * 0.065 + sin(w_phase_c) * 0.045,
			cos(w_phase_a) * 0.095 - sin(w_phase_b) * 0.065 + cos(w_phase_c) * 0.045
		) * (0.45 + 0.55 * interior_zone);

		// Combine rim-only fine meniscus + silky mid/broad convex dome + living mercury sheen wave
		vec2 g_total = g_fine * (1.85 * rim_zone) + g_mid * 1.95 + g_broad * 2.95 + g_wave;
		vec3 n = normalize(vec3(g_total.x, g_total.y, 0.58));

		// === HIGH-CONTRAST STUDIO CHROME ENVIRONMENT REFLECTION ===
		// Specular reflection vector R = reflect(view_in=(0,0,-1), N)
		vec3 refl = reflect(vec3(0.0, 0.0, -1.0), n);
		// Diagonal studio reflection axis matches top-left map lighting (-0.50, -0.86)
		float hy = refl.y * 0.84 + refl.x * 0.54;
		float hx = refl.x * 0.84 - refl.y * 0.54;

		// 1. Rich silky anodized dark horizon reflection valley (smooth rolling chrome, zero harsh jagged ink!)
		float horizon_dark = 1.0 - exp(-pow((hy - 0.10) / 0.31, 2.0)) * 0.78;
		// 2. Silky overhead sky reflection + crisp focused studio softbox highlight ribbon (preserves deep hue!)
		float sky_sheet = smoothstep(0.08, -0.32, hy);
		float sky_strip = exp(-pow((hy + 0.46) / 0.145, 2.0)) * (0.86 + 0.14 * cos(hx * 2.6));
		// 3. Gleaming lower-right curved metallic bounce rim
		float lower_bounce = smoothstep(0.22, 0.60, hy) * (0.76 + 0.24 * exp(-pow(hx / 0.72, 2.0)));
		// 4. Razor-sharp wet liquid-metal specular glint
		vec3 light_dir = normalize(vec3(-0.48, -0.58, 0.65));
		vec3 half_vec = normalize(light_dir + vec3(0.0, 0.0, 1.0));
		float spec_pin = pow(max(dot(n, half_vec), 0.0), 52.0);
		// 5. Crisp curved Fresnel metallic rim around every bead & tendril perimeter
		float fresnel = pow(1.0 - clamp(n.z, 0.0, 1.0), 2.35);

		// Calibrated Anodized Metal Color Stops (deep saturated metal body, silky T-1000 silver for White):
		vec3 dark_metal = (sat > 0.14)
			? (pigment * pigment * vec3(0.24, 0.18, 0.15) + pigment * 0.09)
			: vec3(0.18, 0.24, 0.31);
		// Rich molten 24K bronze shadow for Yellow team
		dark_metal = mix(dark_metal, vec3(0.28, 0.13, 0.018), is_gold * 0.72);

		// Vibrant saturated anodized metallic mid-tone (never chalky pastel!)
		vec3 mid_metal = (sat > 0.14) ? (pigment * 1.06) : vec3(0.60, 0.68, 0.77);
		mid_metal = mix(mid_metal, vec3(0.98, 0.74, 0.12), is_gold * 0.55);

		// Focused metallic chrome specular ribbon tint
		vec3 spec_tint = (sat > 0.14)
			? mix(pigment, vec3(1.0, 0.99, 0.94), 0.60)
			: vec3(0.96, 0.99, 1.0);
		spec_tint = mix(spec_tint, vec3(1.0, 0.94, 0.66), is_gold * 0.72);

		// Compose mirror chrome reflection layers with zero pastel washout
		vec3 lit = mix(dark_metal, mid_metal, clamp(horizon_dark * (0.42 + 0.58 * sky_sheet), 0.0, 1.0));
		// Gleaming curved lower-right metallic reflection band
		lit += mid_metal * lower_bounce * 0.72;
		// Crisp studio softbox highlight ribbon (narrow & glossy, NOT washing entire upper half white!)
		lit = mix(lit, spec_tint, clamp(sky_strip * 0.76 + sky_sheet * 0.08, 0.0, 0.80));
		// Razor-bright wet pinpoint specular glints
		lit += mix(spec_tint, vec3(1.0, 0.99, 0.96), 0.55) * spec_pin * 1.10;
		// Gleaming grazing chrome rim highlight wrapping droplet contours
		lit += mix(mid_metal, spec_tint, 0.52) * fresnel * (sat > 0.14 ? 0.62 : 0.42);

		lit *= hp_luster;

		// Hair-thin crisp dark chrome meniscus contour right at outer edge for razor readability
		float outer_edge = smoothstep(0.17, 0.23, h_sum) * (1.0 - smoothstep(0.24, 0.36, h_sum));
		lit *= (1.0 - outer_edge * 0.44);

		// White-hot molten metal welding seam right where opposing liquid armies clash!
		if (clash_seam > 0.01) {
			float shimmer = 0.80 + 0.20 * sin(sim_time * 24.0 + uv.x * 190.0 - uv.y * 140.0);
			vec3 molten_hot = vec3(1.0, 0.96, 0.80);
			lit = mix(lit, molten_hot, clamp(clash_seam * 0.72, 0.0, 0.82));
			lit += molten_hot * clash_seam * clash_seam * 0.48 * shimmer;
		}

		// Preserve translucent alpha cleanly for cloaked/phasing states
		float alpha = clamp(body_mask * clamp(h_sum * 2.35, 0.58, 1.0), 0.0, 1.0);
		COLOR = vec4(clamp(lit, vec3(0.0), vec3(1.0)), alpha);
	}
}
