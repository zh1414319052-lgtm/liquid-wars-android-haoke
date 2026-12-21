// SPDX-License-Identifier: GPL-3.0-or-later
// Only applied to the HUD during an edge drag. The world underneath
// retains its own opacity. A single smooth fade follows the fingertip.
shader_type canvas_item;
render_mode unshaded;
uniform vec4 drag = vec4(-300.0, -300.0, 1600.0, 720.0);
void fragment() {
    vec2 delta = SCREEN_UV * drag.zw - drag.xy;
    COLOR.a *= mix(0.16, 1.0, smoothstep(24.0*24.0, 119.0*119.0, dot(delta,delta)));
}
