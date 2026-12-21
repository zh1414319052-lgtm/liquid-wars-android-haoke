// SPDX-License-Identifier: GPL-3.0-or-later
// A narrow lip and a broader crown. The height and velocity in this include
// are sampled by both the skin mesh and the droplets that leave its surface.
vec4 tide_read(vec2 point){
    vec2 shore_uv=clamp(point/span,vec2(.001),vec2(.999));
    return textureLod(field_tex,shore_uv,0.);
}
float level_at(vec2 point){
    return tide_read(point).r;
}
float head(vec2 p,float t,float low){
    float q=level_at(p);
    if(q<.003)return -.59;
    vec2 dx=vec2(6.75,0.);
    vec2 dz=vec2(0.,6.75);
    float core=.18*q+.134*(level_at(p-dx)+level_at(p+dx)+level_at(p-dz)+level_at(p+dz));
    vec2 a=vec2(7.8,7.8),b=vec2(7.8,-7.8);
    core+=.071*(level_at(p-a)+level_at(p+a)+level_at(p-b)+level_at(p+b));
    float rim=smoothstep(.043,.16,q)*(1.-smoothstep(.166,.51,q));
    float wave=sin(dot(p,vec2(.119,.234))+t*3.44)+.71*cos(dot(p,vec2(-.179,.107))+t*3.);
    float swell=sin(dot(p,vec2(.369,-.261))+t*3.9+wave*.38);
    return -.29+smoothstep(.026,.19,q)*1.21+.42*rim+
        q*1.67+pow(max(.001,core),1.41)*6.9+q*(wave*.51+swell*.27)*(1.-.82*low);
}
