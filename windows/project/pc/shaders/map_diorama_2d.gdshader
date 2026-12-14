shader_type canvas_item;
// PC Diorama 2D Map Shader: turns every classic & 4x map into a sculpted miniature battlefield
// using the live C++ wall_mask (R=current wall, G=bevel height, B=original wall before Stone Eater).

uniform sampler2D wall_mask : filter_linear, repeat_disable;
uniform vec2 map_texel = vec2(0.00125, 0.0020833);
uniform float sim_time = 0.0;
uniform vec3 theme_tint = vec3(0.55, 0.78, 0.92); // subtle specular/ambient tint per biome
uniform float shadow_strength = 0.52;
uniform float relief_strength = 1.0;
uniform float pre_shaded = 1.0; // 1.0 = new 2K/4K PC pre-shaded diorama maps (complementary lighting, no double-darkening)

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

void fragment() {
	vec2 uv = UV;
	vec4 base = texture(TEXTURE, uv);

	// Crisp subtle unsharp mask on high-DPI PC monitors
	vec3 blur = (
		texture(TEXTURE, uv + vec2(map_texel.x, 0.0)).rgb +
		texture(TEXTURE, uv - vec2(map_texel.x, 0.0)).rgb +
		texture(TEXTURE, uv + vec2(0.0, map_texel.y)).rgb +
		texture(TEXTURE, uv - vec2(0.0, map_texel.y)).rgb
	) * 0.25;
	vec3 col = clamp(base.rgb + (base.rgb - blur) * 0.28, vec3(0.0), vec3(1.0));

	vec4 wm = texture(wall_mask, uv);
	float is_wall = wm.r;
	float elev = wm.g;
	float orig_wall = wm.b;

	// Directional cast shadow onto walkable floor from top-left sunlight
	vec2 sun_step = vec2(-2.2, -2.0) * map_texel;
	float sh = 0.0;
	sh += texture(wall_mask, uv + sun_step * 1.0).r * 0.26;
	sh += texture(wall_mask, uv + sun_step * 2.2).r * 0.24;
	sh += texture(wall_mask, uv + sun_step * 3.8).r * 0.20;
	sh += texture(wall_mask, uv + sun_step * 5.6).r * 0.16;
	sh += texture(wall_mask, uv + sun_step * 7.8).r * 0.14;

	// Ambient occlusion right along every wall base
	float ao_n =
		texture(wall_mask, uv + vec2(map_texel.x * 2.2, 0.0)).r +
		texture(wall_mask, uv - vec2(map_texel.x * 2.2, 0.0)).r +
		texture(wall_mask, uv + vec2(0.0, map_texel.y * 2.2)).r +
		texture(wall_mask, uv - vec2(0.0, map_texel.y * 2.2)).r;
	float floor_ao = clamp(ao_n * 0.25, 0.0, 1.0);

	// Wall sculpted bevel normal from interior elevation gradient
	float gx = texture(wall_mask, uv + vec2(map_texel.x * 2.0, 0.0)).g - texture(wall_mask, uv - vec2(map_texel.x * 2.0, 0.0)).g;
	float gy = texture(wall_mask, uv + vec2(0.0, map_texel.y * 2.0)).g - texture(wall_mask, uv - vec2(0.0, map_texel.y * 2.0)).g;
	vec3 wall_n = normalize(vec3(-gx * 3.8, -gy * 3.8, 0.42));
	vec3 light_dir = normalize(vec3(-0.62, -0.58, 0.53));
	float ndotl = dot(wall_n, light_dir);
	float rim_edge = smoothstep(0.02, 0.22, elev) * (1.0 - smoothstep(0.24, 0.58, elev));

	// Excavated Stone Eater breach detection (was wall, now walkable)
	float breach = smoothstep(0.45, 0.75, orig_wall) * (1.0 - smoothstep(0.25, 0.65, is_wall));

	if (is_wall > 0.5) {
		// Elevated rocky/icy wall top: crisp top-left sunlit ridge + rich deep shadow edge
		float lit = clamp(ndotl * 0.5 + 0.5, 0.0, 1.0);
		float w_mod = mix(1.0, 0.42, pre_shaded);
		vec3 wall_col = col * mix(1.0 - 0.24 * w_mod, 1.0 + 0.18 * w_mod, lit);
		// Sunlit crisp ridge lip on wall cliffs facing light
		float crest_hi = max(0.0, ndotl) * rim_edge * relief_strength * mix(0.34, 0.16, pre_shaded);
		wall_col += mix(vec3(0.95, 0.94, 0.88), theme_tint, 0.45) * crest_hi;
		// Deepen bottom-right cliff overhang slightly for tactile thickness
		float overhang = max(0.0, -ndotl) * rim_edge * relief_strength * mix(0.32, 0.14, pre_shaded);
		wall_col *= (1.0 - overhang);
		col = wall_col;
	} else {
		// Walkable battlefield floor: calibrated so pre-shaded 2K PC maps stay rich & crisp (no double darkening!)
		col *= mix(0.88, 0.96, pre_shaded);
		float sh_mul = mix(1.0, 0.34, pre_shaded);
		float total_shadow = clamp((sh * shadow_strength + floor_ao * 0.26) * sh_mul, 0.0, 0.62);
		col *= (1.0 - total_shadow * relief_strength);
		// Subtle living ambient caustics / terrain shimmer on open floor
		float shimmer = sin(uv.x * 28.0 + sim_time * 0.85) * cos(uv.y * 22.0 - sim_time * 0.65);
		col += theme_tint * (0.012 + 0.008 * shimmer) * (1.0 - total_shadow);

		// Sculpted rubble breach floor carved by Stone Eater
		if (breach > 0.05) {
			float grain = hash21(floor(uv / map_texel * 0.5));
			vec3 rubble = mix(col * 0.52, vec3(0.24, 0.22, 0.20) + theme_tint * 0.12, 0.62);
			rubble *= (0.82 + grain * 0.34);
			// Charred inner rim around freshly carved passage
			float breach_edge = floor_ao * 0.55;
			rubble *= (1.0 - breach_edge * 0.48);
			col = mix(col, rubble, breach);
		}
	}

	// Subtle cinematic edge vignette integrated into the map canvas
	vec2 ec = (uv - vec2(0.5)) * 2.0;
	float vig = 1.0 - dot(ec * vec2(0.42, 0.46), ec * vec2(0.42, 0.46)) * 0.24;
	col *= clamp(vig, 0.78, 1.0);

	COLOR = vec4(clamp(col, vec3(0.0), vec3(1.0)), base.a);
}
