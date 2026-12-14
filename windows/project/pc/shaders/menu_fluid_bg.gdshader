shader_type canvas_item;
// Smooth GPU Liquid Aurora Backdrop for PC Main Menu & LAN Lobby.

uniform float time_sec = 0.0;

void fragment() {
	vec2 uv = UV;
	vec2 p = (uv - vec2(0.5)) * vec2(1.78, 1.0);

	// 4 drifting liquid metaball lobes representing opposing liquid armies
	vec2 c1 = vec2(-0.52 + 0.16 * sin(time_sec * 0.32), -0.18 + 0.14 * cos(time_sec * 0.27));
	vec2 c2 = vec2( 0.48 + 0.18 * cos(time_sec * 0.29),  0.22 + 0.15 * sin(time_sec * 0.35));
	vec2 c3 = vec2( 0.06 + 0.22 * sin(time_sec * 0.24 + 1.8), -0.26 + 0.16 * cos(time_sec * 0.31));
	vec2 c4 = vec2(-0.18 + 0.20 * cos(time_sec * 0.26 + 3.1),  0.30 + 0.12 * sin(time_sec * 0.28));

	float f1 = exp(-dot(p - c1, p - c1) * 3.8);
	float f2 = exp(-dot(p - c2, p - c2) * 4.2);
	float f3 = exp(-dot(p - c3, p - c3) * 4.6);
	float f4 = exp(-dot(p - c4, p - c4) * 5.0);

	// Deep slate-ocean base with gentle liquid current caustic waves
	float caustic = sin(p.x * 7.0 + time_sec * 0.65 + sin(p.y * 5.5 - time_sec * 0.45)) * 0.5 + 0.5;
	vec3 bg = mix(vec3(0.032, 0.072, 0.092), vec3(0.052, 0.118, 0.140), caustic * 0.45 + (1.0 - uv.y) * 0.55);

	// Soft blended liquid glow fields (restrained so foreground UI stays ultra legible)
	bg += vec3(0.08, 0.38, 0.28) * f1 * 0.52;
	bg += vec3(0.08, 0.28, 0.48) * f2 * 0.50;
	bg += vec3(0.38, 0.26, 0.10) * f3 * 0.32;
	bg += vec3(0.28, 0.14, 0.42) * f4 * 0.32;

	// Subtle glossy contour rings where metaball fields meet
	float field_sum = f1 + f2 + f3 + f4;
	float contour = smoothstep(0.55, 0.62, field_sum) * (1.0 - smoothstep(0.62, 0.72, field_sum));
	bg += vec3(0.45, 0.85, 0.78) * contour * 0.16;

	// Edge vignette
	float vig = 1.0 - dot((uv - 0.5) * 1.35, (uv - 0.5) * 1.35) * 0.38;
	COLOR = vec4(bg * clamp(vig, 0.65, 1.0), 1.0);
}
