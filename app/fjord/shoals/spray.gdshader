// SPDX-License-Identifier: GPL-3.0-or-later
// Two bounded streams in a single draw: glints which ride real drops,
// and parabolic spray emitted at measured points of contact.
shader_type spatial;
render_mode unshaded, cull_back;
uniform sampler2D field_tex:filter_linear,repeat_disable;
uniform vec3 tones[6];
uniform vec2 directions[6];
uniform vec4 effects[6];
uniform float clock=0.;
uniform float quiet=0.;
uniform float scale_up=1.;
varying vec3 diffuse;
varying float hit;
const vec2 span=vec2(1200.,720.);
#include "res://shoals/meniscus.gdshaderinc"
void vertex(){
    vec2 site=MODEL_MATRIX[3].xz;
    float phase=INSTANCE_CUSTOM.y;
    int side=clamp(int(INSTANCE_CUSTOM.x+.5),0,5);
    vec2 stream=directions[side];
    vec4 mood=effects[side];
    vec3 primary=tones[side];
    vec2 off=vec2(.0);
    float lift=.0;
    float scale=.0;
    float stretch=.0;
    float drive=clamp(length(stream),.0,1.);
    float t=clock*(1.-quiet*.9);
    vec2 yaw=vec2(cos(phase*6.283185),sin(phase*6.283185));
    hit=.0;
    if(INSTANCE_CUSTOM.w>=0.){
        // Launches are accumulated over a short interval, not per dot.
        float age=clamp(INSTANCE_CUSTOM.w,.0,1.);
        float arc=4.*age*(1.-age);
        float energy=INSTANCE_CUSTOM.z;
        float size=fract(phase*13.14);
        lift=7.46+(5.+12.*size+9.1*energy)*arc;
        off=yaw*(1.+age*(14.+size*11.+energy*17.));
        scale=(.41+1.07*size)*sqrt(arc)*min(scale_up,1.29);
        hit=.32+.57*fract(phase*17.047);
        stretch=1.+.61*abs(age*2.-1.);
        vec3 axis=normalize(vec3(yaw.x,(1.-2.*age)*2.31,yaw.y));
        VERTEX+=axis*dot(axis,VERTEX)*.75;
        NORMAL-=axis*dot(axis,NORMAL)*.428571;
    }else{
        vec2 dx=vec2(4.8,0.),dz=dx.yx;
        vec2 slope=vec2(level_at(site-dx)-level_at(site+dx),level_at(site-dz)-level_at(site+dz));
        vec4 here=tide_read(site);
        float edge=smoothstep(.22,.88,length(slope));
        float h=here.r;
        float seed=INSTANCE_CUSTOM.z;
        float age=fract(t*(.59+.42*seed)+phase);
        float arc=4.*age*(1.-age);
        vec2 outwards=normalize(slope+yaw*.27);
        float velocity=(.14+.86*drive)*(.83+.22*seed);
        float awake=1.-mood.x;
        float crest=clamp(.16+.67*edge+.19*drive,.0,1.);
        float island=step(.05,h)*(1.-smoothstep(.58,.97,h));
        float fly=max(edge,island)*arc*velocity*awake*(1.-quiet);
        off=(outwards*(6.8+7.65*seed)+yaw*4.23-stream*age*11.73)*fly;
        lift=2.54+6.6*h+1.21*arc-1.49*(1.-edge);
        lift+=arc*(fly*(2.64+6.48*phase)+island*2.);
        scale=(.56+.93*seed)*(.57+.51*crest)*smoothstep(.01,.34,arc);
        scale*=clamp(.31+edge+drive,.32,1.16)*mix(1.,.71,quiet)*min(scale_up,1.23);
        stretch=.78+.4*fly;
        primary=mix(primary,vec3(.765,.956,1.),mood.x*.64);
    }
    float shear=min(.53,drive*.33);
    VERTEX.y*=stretch;
    NORMAL.y/=stretch;
    VERTEX.xz+=stream*dot(stream,VERTEX.xz)*shear;
    NORMAL.xz-=stream*dot(stream,NORMAL.xz)*shear/(1.+shear*dot(stream,stream));
    NORMAL=normalize(NORMAL);
    VERTEX*=scale;
    VERTEX+=vec3(off.x,lift,off.y);
    diffuse=primary;
}
void fragment(){
    vec3 n=normalize(NORMAL);
    vec3 lamp=normalize(vec3(-.45,.52,.69));
    float light=clamp(dot(n,lamp),.0,1.);
    vec3 crest=mix(diffuse,vec3(1.),.57);
    vec3 ink=diffuse*(.39+.61*light)+crest*pow(1.-max(.0,n.z),2.)*.56;
    vec3 shine=vec3(1.,1.,.94)*pow(light,17.);
    ink+=shine+.51*crest*pow(max(.0,dot(n,vec3(.52,-.73,.425))),9.);
    ink+=vec3(.8,.75,.41)*pow(1.-clamp(n.z,.0,1.),1.21)*hit;
    ALBEDO=clamp(mix(ink,vec3(1.,.89,.72),hit*.28),vec3(0.),vec3(1.));
}
