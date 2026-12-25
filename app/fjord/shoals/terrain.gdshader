// SPDX-License-Identifier: GPL-3.0-or-later
// The ground is a Cycles picture taken from the angle of the game camera,
// with the height of every pixel beside it. Each fragment is put back where
// it really stands, so drops pass behind rocks, climb ramps and light the
// very cliff they touch.
shader_type spatial;
render_mode unshaded,cull_disabled;
uniform sampler2D albedo_map: source_color,filter_linear_mipmap,repeat_disable;
uniform sampler2D height_map: filter_linear,repeat_disable;
uniform sampler2D tier_map: filter_linear,repeat_disable;
uniform sampler2D field_tex: filter_linear,repeat_disable;
uniform sampler2D grain: filter_linear_mipmap,repeat_enable;
uniform vec3 tones[6];
uniform vec2 span=vec2(1200.,720.);
uniform float margin=64.;
uniform vec3 beyond=vec3(.01,.012,.02);
uniform vec3 cold_spot=vec3(0.);
uniform bool dug=false;
uniform float clock=0.;
varying vec2 plane;
const float SE=.88294759;
const float CE=.46947156;
void vertex(){
    plane=(MODEL_MATRIX*vec4(VERTEX,1.)).xz;
}
void fragment(){
    float down=plane.y*SE;
    vec2 whole=vec2(span.x,span.y*SE)+2.*margin;
    vec2 put=vec2(plane.x,down)+margin;
    // Past its border the picture folds back on itself and dies away in the
    // dark, so a corner of the chart never shows a hard end.
    vec2 low=vec2(16.);
    vec2 top=whole-16.;
    vec2 past=max(low-put,put-top);
    vec2 uv=clamp(low+abs(put-low)-2.*max(low+abs(put-low)-top,vec2(0.)),vec2(0.),whole)/whole;
    float high=texture(height_map,uv).r*192.-64.;
    vec2 pt=vec2(plane.x,(down+high*CE)/SE);
    vec3 c=texture(albedo_map,uv).rgb;
    // Close up the picture is larger than life. Firm its edges a little and
    // lay fine grit over it. Both fade by themselves as the view pulls back.
    c=max(c*.4,c+(c-texture(albedo_map,uv,1.7).rgb)*.5);
    c*=.79+.24*texture(grain,plane*.0156).r+.18*texture(grain,plane.yx*.0413+.27).g;
    vec2 cell=pt/span;
    if(dug){
        // Digging lowers the rock to the floor it stands on. On a cliff the
        // picture reaches both floors, so keep the one that is really there.
        float bottom=texture(tier_map,cell).r*127.5;
        vec2 floor_pt=vec2(plane.x,(down+bottom*CE)/SE);
        float there=texture(tier_map,floor_pt/span).r*127.5;
        if(abs(there-bottom)>5.){
            bottom=there;
            floor_pt=vec2(plane.x,(down+bottom*CE)/SE);
            there=texture(tier_map,floor_pt/span).r*127.5;
        }
        float cut=texture(field_tex,floor_pt/span).a*step(abs(there-bottom),5.);
        if(cut>.16){
            // Broken rock in the colours around it: soft ground, loose grit
            // and a lit lip, never a black hole.
            vec3 around=texture(albedo_map,uv,5.).rgb;
            float grit=texture(grain,floor_pt*.031).r*.62+texture(grain,floor_pt.yx*.083+.4).g*.38;
            vec3 rubble=around*(.40+.52*smoothstep(.22,.78,grit));
            float heap=smoothstep(.14,.36,cut);
            c=mix(c,rubble,heap);
            c+=(around*.55+.03)*smoothstep(.18,.32,cut)*(1.-smoothstep(.40,.66,cut));
            high=mix(high,min(high,bottom),step(.29,cut));
            pt=floor_pt;
            cell=pt/span;
        }
    }
    vec2 rim=step(vec2(0.),cell)*step(cell,vec2(1.));
    vec4 state=texture(field_tex,cell)*rim.x*rim.y;
    float mass=state.r;
    float wake=state.b;
    ivec2 grid=textureSize(field_tex,0);
    int army=clamp(int(floor(texelFetch(field_tex,clamp(ivec2(cell*vec2(grid)),ivec2(0),grid-1),0).g*6.375+.001)),0,5);
    vec3 ink=tones[army];
    float pulse=.65+.35*cos(clock*2.9+pt.x*.049+pt.y*.105);
    float edge=max(0.,wake-mass*.68);
    // The crowd casts no shadow. It only lights the ground around it.
    c+=ink*ink*(wake*.150+edge*(.120+.060*pulse));
    if(cold_spot.z>.0004){
        vec2 delta=(pt-cold_spot.xy)*.008;
        c+=vec3(.016,.033,.048)*cold_spot.z/(1.+dot(delta,delta));
    }
    float out_there=max(past.x,past.y);
    c=mix(c,beyond,.94*smoothstep(-34.,40.,out_there)+.06*smoothstep(40.,130.,out_there));
    ALBEDO=c;
    // Everything drawn flat on the floor sits a little above it.
    vec4 seen=PROJECTION_MATRIX*VIEW_MATRIX*vec4(pt.x,high-2.4,pt.y,1.);
    float z=seen.z/seen.w;
    #if CURRENT_RENDERER == RENDERER_COMPATIBILITY
    z=z*.5+.5;
    #endif
    DEPTH=z;
}
