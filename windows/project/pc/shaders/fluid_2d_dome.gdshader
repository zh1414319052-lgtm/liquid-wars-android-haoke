shader_type canvas_item;
// Pass 1.5 (1/4-res): Generates a silky broad convex dome heightfield (R) and medium liquid swell field (G)
// from Pass 1 raw_fluid alpha so thick pools gain continuous 3D dome curvature for mirror-chrome reflections.

uniform sampler2D raw_fluid : filter_linear, repeat_disable;
uniform vec2 dome_texel = vec2(0.0025, 0.004444);

void fragment() {
	vec2 uv = UV;
	float c0 = texture(raw_fluid, uv).a;

	// Medium liquid-swell ring (radius ~1.4 dome texels = ~5.6 full-res px)
	vec2 r1 = dome_texel * 1.45;
	vec2 d1 = r1 * 0.7071;
	float m_sum = c0 * 0.22;
	m_sum += (
		texture(raw_fluid, uv + vec2(r1.x, 0.0)).a +
		texture(raw_fluid, uv - vec2(r1.x, 0.0)).a +
		texture(raw_fluid, uv + vec2(0.0, r1.y)).a +
		texture(raw_fluid, uv - vec2(0.0, r1.y)).a
	) * 0.11;
	m_sum += (
		texture(raw_fluid, uv + vec2(d1.x, d1.y)).a +
		texture(raw_fluid, uv + vec2(-d1.x, d1.y)).a +
		texture(raw_fluid, uv + vec2(d1.x, -d1.y)).a +
		texture(raw_fluid, uv + vec2(-d1.x, -d1.y)).a
	) * 0.085;

	// Broad convex pillow dome rings (radius ~3.0 & ~5.4 dome texels = ~12..22 full-res px)
	vec2 r2 = dome_texel * 3.1;
	vec2 d2 = r2 * 0.7071;
	vec2 r3 = dome_texel * 5.6;
	vec2 d3 = r3 * 0.7071;

	float b_sum = m_sum * 0.34;
	b_sum += (
		texture(raw_fluid, uv + vec2(r2.x, 0.0)).a +
		texture(raw_fluid, uv - vec2(r2.x, 0.0)).a +
		texture(raw_fluid, uv + vec2(0.0, r2.y)).a +
		texture(raw_fluid, uv - vec2(0.0, r2.y)).a +
		texture(raw_fluid, uv + vec2(d2.x, d2.y)).a +
		texture(raw_fluid, uv + vec2(-d2.x, d2.y)).a +
		texture(raw_fluid, uv + vec2(d2.x, -d2.y)).a +
		texture(raw_fluid, uv + vec2(-d2.x, -d2.y)).a
	) * 0.052;
	b_sum += (
		texture(raw_fluid, uv + vec2(r3.x, 0.0)).a +
		texture(raw_fluid, uv - vec2(r3.x, 0.0)).a +
		texture(raw_fluid, uv + vec2(0.0, r3.y)).a +
		texture(raw_fluid, uv - vec2(0.0, r3.y)).a +
		texture(raw_fluid, uv + vec2(d3.x, d3.y)).a +
		texture(raw_fluid, uv + vec2(-d3.x, d3.y)).a +
		texture(raw_fluid, uv + vec2(d3.x, -d3.y)).a +
		texture(raw_fluid, uv + vec2(-d3.x, -d3.y)).a
	) * 0.030;

	// Smooth dome height curves: R = broad convex dome, G = medium swell
	float dome_h = 1.0 - exp(-b_sum * 2.4);
	float mid_h = 1.0 - exp(-m_sum * 2.2);
	COLOR = vec4(dome_h, mid_h, c0, 1.0);
}
