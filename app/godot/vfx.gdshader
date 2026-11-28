shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
// 4x4 procedural VFX atlas with per-instance tile selector and HDR bloom boost.
uniform sampler2D vfx_atlas : source_color, filter_linear_mipmap, repeat_disable;

varying vec4 tint;
varying float tile_index;
varying float hdr_boost;

void vertex() {
    tint = COLOR;
    tile_index = floor(INSTANCE_CUSTOM.r * 16.0 + 0.5);
    hdr_boost = max(0.6, INSTANCE_CUSTOM.g * 3.0);
}

void fragment() {
    float idx = clamp(tile_index, 0.0, 15.0);
    vec2 cell = vec2(mod(idx, 4.0), floor(idx / 4.0));
    // Clamp mip LOD within each 128px tile to avoid cross-tile bleed.
    vec2 footprint = max(abs(dFdx(UV)), abs(dFdy(UV))) * 128.0;
    float lod = clamp(log2(max(max(footprint.x, footprint.y), 1.0)), 0.0, 4.0);
    vec4 tex = textureLod(vfx_atlas, (UV + cell) * 0.25, lod);
    ALBEDO = tex.rgb * tint.rgb * hdr_boost;
    ALPHA = tex.a * tint.a;
}
