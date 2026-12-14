shader_type canvas_item;
// PC 2D Black Hole Accretion Disk & Gravitational Lensing Shader.

uniform float sim_time = 0.0;
uniform float intensity = 1.0; // ramps 0.25 during 1.5s warning -> 1.0 full pull

void fragment() {
	vec2 p = (UV - vec2(0.5)) * 2.0;
	float r = length(p);
	if (r > 1.0) {
		discard;
	}
	float ang = atan(p.y, p.x);

	// Deep void event horizon core
	float core = 1.0 - smoothstep(0.14, 0.24, r);
	// Blazing violet-gold relativistic photon ring
	float photon_ring = exp(-pow((r - 0.25) / 0.048, 2.0));
	// Swirling accretion spiral arms
	float spiral_a = sin(ang * 4.0 + 7.5 / max(r, 0.12) - sim_time * 5.8) * 0.5 + 0.5;
	float spiral_b = cos(ang * 7.0 + 11.0 / max(r, 0.15) - sim_time * 8.4) * 0.5 + 0.5;
	float disk = smoothstep(0.98, 0.26, r) * smoothstep(0.16, 0.28, r);
	float arms = pow(spiral_a * 0.65 + spiral_b * 0.35, 1.6);

	// Outer warning/pull pulse wave
	float wave = exp(-pow(fract(r * 2.4 + sim_time * 0.85) - 0.5, 2.0) * 28.0) * (1.0 - r);

	vec3 col = vec3(0.0);
	col += mix(vec3(0.42, 0.16, 0.86), vec3(0.98, 0.62, 0.96), arms) * disk * (0.55 + 0.85 * arms) * intensity;
	col += vec3(1.0, 0.92, 0.78) * photon_ring * (0.95 + 0.35 * sin(sim_time * 12.0 + ang * 2.0));
	col += vec3(0.68, 0.48, 1.0) * wave * 0.42 * intensity;
	col = mix(col, vec3(0.015, 0.005, 0.03), core);

	float alpha = clamp(core * 0.98 + photon_ring * 0.95 + disk * (0.38 + 0.52 * arms) * intensity + wave * 0.30, 0.0, 1.0);
	COLOR = vec4(col, alpha);
}
