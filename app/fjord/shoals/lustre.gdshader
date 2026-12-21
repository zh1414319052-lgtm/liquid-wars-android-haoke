// SPDX-License-Identifier: GPL-3.0-or-later
// Each solid has one mesh surface. Sample the corresponding finish twice,
// in view space. This keeps the highlights on the silhouette as it turns.
shader_type spatial;
render_mode unshaded,cull_disabled;
uniform sampler2D studio:filter_linear,repeat_disable;
uniform float gain=1.;
uniform bool medallion=false;
uniform float flashing=0.;
uniform float horizon=0.;
uniform vec3 tone=vec3(1.);
varying vec3 local_pos;
varying vec3 relative_to_focus;
void vertex(){
    local_pos=VERTEX;
    relative_to_focus=mat3(MODELVIEW_MATRIX)*VERTEX/length(MODEL_MATRIX[0].xyz);
}
vec3 recover(vec2 uv){
    vec3 level=texture(studio,uv).rgb;
    level*=level;
    return level/max(vec3(.005),1.-level);
}
void fragment(){
    vec3 n=normalize(NORMAL);
    n=FRONT_FACING?n:-n;
    float k=clamp(floor(UV.x*10.+.0001),0.,9.);
    vec2 tile=vec2(mod(k,5.),floor(k*.2));
    // The bulbs sit 30–50 units away. On an anchor, the light seen by one
    // fluke is substantially different from the one seen by the other.
    vec3 eye=vec3(0.,0.,1.);
    vec3 delta=relative_to_focus-3.*n;
    vec3 ray=reflect(-eye,n);
    vec3 bounced=normalize(ray+delta*.0233);
    vec3 guide=normalize(bounced+eye);
    vec3 ref=normalize(mix(n,guide,smoothstep(.05,.35,n.z)));
    vec2 at=(vec2(.5)+vec2(ref.x,-ref.y)*.4668+tile)*vec2(.2,.25);
    vec3 spec=recover(at);
    vec3 base=recover(at+vec2(0.,.5));
    vec3 sheen=mix(spec,base,COLOR.rgb);
    float hot=float(k==2.||k==9.);
    float occlamp=1.-min(.46,max(0.,UV.y-.048)*mix(k==8.?.14:.39,.16,hot));
    float response=1.+clamp(dot(delta,ray)*.014,-.24,.24);
    float polished=float(k==0.||k==3.||k==6.);
    vec3 lit=sheen*occlamp*gain*mix(1.,response,polished);
    // The dark recess of a fixed pickup reflects mostly the floor.
    // The raised gold and luminous gems remain exposed to the overhead rig.
    if(medallion){
        float m=max(COLOR.r,max(COLOR.g,COLOR.b));
        lit*=mix(.062,1.51,smoothstep(.016,.482,m));
        lit*=mix(vec3(.38),vec3(1.03),smoothstep(vec3(.0),vec3(.28),COLOR.rgb));
    }
    float sweep=abs(local_pos.x-.47*local_pos.z-horizon);
    lit+=tone*flashing*(.135+.39*(1.-smoothstep(.11,2.64,sweep)));
    vec3 hi=1.055*pow(max(lit,vec3(.00001)),vec3(1./2.4))-.055;
    vec3 srgb=mix(lit*12.92,hi,step(vec3(.0031308),lit));
    ALBEDO=OUTPUT_IS_SRGB?clamp(srgb,vec3(.0),vec3(1.)):lit;
}
