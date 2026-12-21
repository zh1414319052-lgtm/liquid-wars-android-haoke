// SPDX-License-Identifier: GPL-3.0-or-later
shader_type spatial;
render_mode unshaded, cull_back, depth_draw_never;
varying vec3 q;
varying vec4 dye;
varying vec4 phase;
uniform float clock;
uniform float calm;
void vertex(){
    q=VERTEX;
    dye=COLOR;
    phase=INSTANCE_CUSTOM;
}
float cell(vec2 point){
    vec2 d=vec2(1.,1.7320508);
    vec2 a=mod(point,d)-.5*d;
    vec2 b=mod(point-.5*d,d)-.5*d;
    vec2 plane=abs(dot(a,a)<dot(b,b)?a:b);
    return max(plane.x,dot(plane,vec2(.5,.8660254)));
}
float line(float x,float w){return 1.-smoothstep(.0,w+.46*fwidth(x),abs(x));}
void fragment(){
    if(q.y<-.14)discard;
    float facing=clamp(normalize(NORMAL).z,.0,1.);
    float edge=pow(1.-facing,2.);
    float time=clock*(1.-.9*calm);
    float az=atan(q.z,q.x+.00001);
    float lat=asin(clamp(q.y,-.9999,.9999));
    float hex=cell(vec2(az*2.86479,lat*3.04+time*.169));
    float panel=line(hex-.5,.032)*(1.-smoothstep(.91,1.51,lat));
    float scallop=.19*pow(.5+.5*cos(az*12.-time*2.),4.);
    float band=line(q.y-.13-scallop,.036);
    float light=line(q.y-fract(.42*time+phase.y),.247);
    float crest=line(facing-.131,.123);
    float belly=pow(1.-max(.0,q.y),3.);
    float shine=edge*.92+.63*band+.44*light+.127*panel+.46*belly;
    vec3 tint=mix(dye.rgb,vec3(.935,1.,1.),clamp(shine,.0,.86));
    float alpha=.063+.64*edge+.23*panel+.48*band+.149*light+.57*crest+.21*belly;
    ALBEDO=tint;
    ALPHA=clamp(alpha*dye.a,.0,.995);
}
